# SPDX-License-Identifier: MPL-2.0
"""Arrange profiled SPARC sections while preserving pinned addresses."""
from bisect import bisect_left
from collections import defaultdict
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys


def distant_pairs(peers):
    # Match incoming activity against code that stays on the destination
    # page. Forward prioritizes late samples, backward prioritizes the
    # aggregated operation and application bits at the low end.
    reverse = bytes(int(f'{n:08b}'[::-1], 2) for n in range(256))
    width = (max((left | rest).bit_length() for _, _, _, left, rest in peers) + 7) // 8

    def backward(mask):
        return int.from_bytes(mask.to_bytes(width, 'little').translate(reverse), 'big')

    forward = sorted((rest, i) for i, (_, _, _, _, rest) in enumerate(peers))
    reverse_order = sorted((backward(rest), i) for rest, i in forward)
    for i, (_, _, _, incoming, _) in enumerate(peers):
        # Tie-break equal masks by position to distribute common masks
        # over the image. Keep temporary storage bounded per query.
        neighbors = set()
        for destinations, key in ((forward, incoming), (reverse_order, backward(incoming))):
            center = bisect_left(destinations, (key, i))
            for _, j in destinations[max(0, center-8):center+8]:
                if abs(i-j) > 48:
                    neighbors.add(j)
        for j in sorted(neighbors):
            yield min(i,j), max(i,j)


def visits(rows, order, blocks):
    """Page intervals for the three grids, including fixed and split inputs."""
    pos = rows[0][0]
    single = defaultdict(int)
    for item in order:
        for off, bits in blocks.get(item, {}).items():
            single[(pos+off)//4096] |= bits
        pos += rows[item][1]
    aligned, shifted = defaultdict(int), defaultdict(int)
    for page, mask in single.items():
        aligned[page//2] |= mask
        shifted[(page+1)//2] |= mask
    return single, aligned, shifted


class Savings:
    """Each bit tracks one interval. Store its page saving in binary planes."""
    def __init__(self, before, after, protected):
        self.planes = []
        self.protected = protected
        for bits in before.values():
            self.change(bits, 0)
        for bits in after.values():
            self.change(0, bits)
        self.refresh()

    def refresh(self):
        available = 0
        for plane in self.planes:
            available |= plane
        self.available = available & ~self.protected

    def change(self, gained, spent):
        # A bit cannot be both gained and spent in one exchange.
        i = 0
        while gained or spent:
            if i == len(self.planes):
                if spent:
                    raise ValueError('interval page budget exceeded')
                self.planes.append(0)
            plane = self.planes[i]
            self.planes[i] ^= gained | spent
            gained &= plane
            spent &= ~plane
            i += 1


def balances(rows, order, blocks, phases):
    # Keep every operation and complete editor's page count at least as
    # good as the strict pass. For the finer windows the original linked
    # image is the ceiling, independently per interval and alignment.
    protected = (1 << (len(phases)+3))-1
    before = visits(rows, range(len(rows)), blocks)
    after = visits(rows, order, blocks)
    return [Savings(a,b,protected) for a,b in zip(before,after,strict=True)]


def refine(rows, order, activity, blocks, fixed, count, *, distant=False, vacancies=False, grouped=False, savings=None):
    # Interval sets on both affected pages have a constant union. A change
    # in the intersection therefore gives the exact change in page visits.
    positions = defaultdict(list)
    pages = defaultdict(int)
    base = rows[0][0]
    for slot, item in enumerate(order):
        end = base + rows[item][1]
        page = base // 4096
        if (item not in fixed and end > base and (end-1)//4096 == page
                and (vacancies or activity.get(item))):
            positions[page].append(slot)
        for delta, mask in blocks.get(item, {}).items():
            pages[(base+delta)//4096] |= mask
        base = end

    if vacancies:
        # A page with no recorded entries cannot absorb a hot run
        # without adding a page for each of its active intervals.
        positions = {page: slots for page, slots in positions.items() if pages.get(page)}

    # Keep straddling and pinned inputs in the cost of their actual pages.
    pinned = defaultdict(int)
    base = rows[0][0]
    for slot, item in enumerate(order):
        if slot not in positions.get(base//4096, ()):
            for delta, mask in blocks.get(item, {}).items():
                pinned[(base+delta)//4096] |= mask
        base += rows[item][1]

    # A slot permutation is only a search view. Consider nonadjacent
    # inputs with similar execution windows inside each movable span.
    # Never cross a page edge, a pinned slot or an unobserved input
    # when using a transferred profile.
    slots_by_rank = {}
    if grouped:
        for slots in positions.values():
            start = 0
            while start < len(slots):
                stop = start+1
                while stop < len(slots) and slots[stop] == slots[stop-1]+1:
                    stop += 1
                span = slots[start:stop]
                if len(span) > 2:
                    ranked = sorted(span, key=lambda slot: activity.get(order[slot], 0))
                    slots_by_rank.update(zip(span,ranked))
                start = stop

    def item_at(rank):
        return order[slots_by_rank.get(rank, rank)]

    buckets = defaultdict(list)
    for page, slots in positions.items():
        for index, start in enumerate(slots):
            size = mask = 0
            for step, last in enumerate(slots[index:index+count]):
                if last != start + step:
                    break
                item = item_at(last)
                bits = activity.get(item, 0)
                if vacancies and step and bool(bits) != bool(mask):
                    break
                size += rows[item][1]
                mask |= bits
                buckets[size].append((page,start,last+1,mask))

    def without(page, start, end):
        mask = pinned[page]
        for slot in positions[page]:
            if not start <= slot < end:
                mask |= activity.get(item_at(slot), 0)
        return mask

    changes = {}
    for peers in buckets.values():
        if len(peers) < 2:
            continue
        if vacancies and (all(t for _,_,_,t in peers) or not any(t for _,_,_,t in peers)):
            continue
        peers = [(p,l,h,t,without(p,l,h) if t else pages[p]) for p,l,h,t in peers]
        if distant:
            if len(peers) <= 49:
                continue
            pairs = distant_pairs(peers)
        else:
            pairs = ((i,j) for i in range(len(peers)) for j in range(i+1,min(i+49,len(peers))))
        for i,j in pairs:
            a, lo, hi, left, x = peers[i]
            b, first, last, right, y = peers[j]
            if vacancies and left and right:
                continue
            if a == b or left == right:
                continue
            old = pages[a] & pages[b]
            new = (x | right) & (y | left)
            if new & ~old and (not savings or new & ~old & ~savings[0].available):
                continue
            score = old.bit_count() - new.bit_count()
            if score < 0:
                continue
            delta = [(old & ~new, new & ~old)] if savings else []
            # Each origin pairs the moved page with a different
            # neighbor. If both runs share a pair its union is fixed.
            for shift in (0, 1):
                peer = ((a+shift)^1)-shift
                if peer == b:
                    if savings:
                        delta.append((0,0))
                    continue
                p = pages.get(peer, 0)
                q = pages.get(((b+shift)^1)-shift, 0)
                old = (pages[a] | p) & (pages[b] | q)
                new = (x | right | p) & (y | left | q)
                gain = old.bit_count() - new.bit_count()
                if gain < 0 or (new & ~old and
                        (not savings or new & ~old & ~savings[shift+1].available)):
                    score = 0
                    break
                if savings:
                    delta.append((old & ~new, new & ~old))
                score += gain
            if score:
                choice = (-score,a,b,lo,hi,first,last,delta)
                # Only one exchange can win for any pair of pages.
                changes[a,b] = min(choice, changes.get((a,b), choice))
    # A later swap must not change either neighbor used in the score.
    # Rebuild by slot index since the two
    # equal-byte runs need not contain equal numbers of sections.
    replacements = {}
    taken = set()
    for _,a,b,lo,hi,first,last,delta in sorted(changes.values()):
        if a in taken or b in taken:
            continue
        if savings:
            # Other disjoint exchanges can still spend the same saving.
            pairs = list(zip(savings, delta, strict=True))
            if any(cost & ~budget.available for budget,(_,cost) in pairs):
                continue
            for budget,(gain,cost) in pairs:
                budget.change(gain,cost)
                budget.refresh()
        taken.update((a-1,a,a+1,b-1,b,b+1))
        # Commit only the exchanged inputs. Preserve the relative order
        # of all other inputs and the exact byte length of each span.
        left = sorted(slots_by_rank.get(k,k) for k in range(lo,hi))
        right = sorted(slots_by_rank.get(k,k) for k in range(first,last))
        for outgoing,incoming in ((left,right),(right,left)):
            for k in outgoing:
                replacements[k] = (k+1, [])
            replacements[outgoing[0]] = (outgoing[0]+1,[order[k] for k in incoming])
    result = []
    i = 0
    while i < len(order):
        if i in replacements:
            i, items = replacements[i]
            result.extend(items)
        else:
            result.append(order[i])
            i += 1
    return result


def interval_tags(phases):
    # Include each operation and complete application as additional
    # intervals, so even their distinct-page totals cannot increase.
    scopes = list(phases.values())
    for start, end in ((1,10),(11,22),(23,31)):
        scopes.append(sum(phases[i] for i in range(start,end+1)))
    # Protect longer periods too. Group consecutive samples within
    # each operation, so a batch never spans e.g. a save and a reopen.
    windows = []
    for mask in phases.values():
        first = (mask & -mask).bit_length()-1
        end = mask.bit_length()
        if mask != (1 << end) - (1 << first):
            raise ValueError('noncontiguous operation')
        for size in (4,16,64,256,1024):
            if size >= end-first:
                break
            for i in range(first,end,size):
                windows.append((1 << min(i+size,end)) - (1 << i))
    scopes.extend(windows)

    def tags(mask):
        if not mask:
            return 0
        tag = 0
        for i, scope in enumerate(scopes):
            if mask & scope:
                tag |= 1 << i
        return (mask << len(scopes)) | tag

    return tags


def boundaries(rows, order, blocks, phases, fixed):
    """Rotate adjacent profiled inputs across one page edge at a time.

    Run last. Compressed masks in refine assume split positions are fixed.
    A rotation can move the split, so charge the original entry offsets.
    Keep each window within two pages, with every outside address fixed.
    """
    tag = interval_tags(phases)
    result = order.copy()
    sizes = [row[1] for row in rows]
    pages = {p:tag(mask) for p,mask in visits(rows,order,blocks)[0].items()}
    base = rows[0][0]
    # A pair is either a single aligned 8 KiB page, or the middle halves
    # of two such pages. The shifted grid has exactly the opposite case.
    # Score serially so neighbors include every preceding accepted change.
    changed = 0
    for direction in (1,-1):
        starts = [base]
        for item in result:
            starts.append(starts[-1]+sizes[item])
        edges = range(base//4096+1,(starts[-1]+4095)//4096)
        for p in edges[::direction]:
            edge = p*4096
            mid = bisect_left(starts,edge)
            lo,hi = mid,mid
            while lo and mid-lo < 6 and starts[lo-1] >= edge-4096:
                item = result[lo-1]
                if item in fixed or not blocks.get(item) or starts[lo] > edge+4096:
                    break
                lo -= 1
            while hi < len(result) and hi-mid < 6 and starts[hi+1] <= edge+4096:
                item = result[hi]
                if item in fixed or not blocks.get(item):
                    break
                hi += 1
            if hi-lo < 2 or starts[lo] >= edge or starts[hi] <= edge:
                continue
            # Bits contributed by immovable neighbors on these two pages.
            outer = [0,0]
            first = max(0,bisect_left(starts,edge-4096)-1)
            stop = min(len(result),bisect_left(starts,edge+4096))
            for slot in (*range(first,lo),*range(hi,stop)):
                for off,bits in blocks.get(result[slot],{}).items():
                    side = (starts[slot]+off)//4096 - p + 1
                    if 0 <= side < 2:
                        outer[side] |= bits
            left,right = map(tag,outer)
            prior = pages.get(p-1,0) & pages.get(p,0)
            a,b = pages.get(p-2,0),pages.get(p+1,0)
            paired = (pages.get(p-1,0)|a) & (pages.get(p,0)|b)
            if not (prior or paired):
                continue
            split = {}

            def cost(items):
                x,y,pos = left,right,starts[lo]
                for item in items:
                    cut = max(0,min(edge-pos,sizes[item]))
                    key = item,cut
                    if key not in split:
                        lmask = rmask = 0
                        for off,bits in blocks[item].items():
                            if off < cut:
                                lmask |= bits
                            else:
                                rmask |= bits
                        split[key] = tag(lmask),tag(rmask)
                    l,r = split[key]
                    x |= l
                    y |= r
                    pos += sizes[item]
                return x,y

            span = result[lo:hi]
            check(cost(span)==(pages.get(p-1,0),pages.get(p,0)), 'inconsistent boundary masks')
            best = 0
            for i in range(mid-lo):
                for j in range(max(i+2,mid-lo),len(span)+1):
                    if starts[lo+j] <= edge:
                        continue
                    for k in range(i+1,j):
                        proposal = span[:i]+span[k:j]+span[i:k]+span[j:]
                        x,y = cost(proposal)
                        now = x & y
                        pair = (x|a) & (y|b)
                        if now & ~prior or pair & ~paired:
                            continue
                        score = (prior ^ now).bit_count() + (paired ^ pair).bit_count()
                        if score > best:
                            best = score
                            choice = proposal,x,y
            if best:
                result[lo:hi],pages[p-1],pages[p] = choice
                for i in range(lo,hi):
                    starts[i+1] = starts[i]+sizes[result[i]]
                changed += 1
    check({p:tag(mask) for p,mask in visits(rows,result,blocks)[0].items() if mask}
          == {p:mask for p,mask in pages.items() if mask}, 'boundary replay mismatch')
    return result,changed


def augment(rows, blocks, phases):
    tags = interval_tags(phases)
    enriched = {}
    activity = {}
    for i, values in blocks.items():
        # Every accepted exchange preserves page boundaries outside
        # its runs. Only originally straddling inputs need entry offsets.
        start, size = rows[i][:2]
        mask = 0
        for bits in values.values():
            mask |= bits
        activity[i] = tags(mask)
        if start//4096 == (start+size-1)//4096:
            enriched[i] = {0:activity[i]}
        else:
            pages = defaultdict(int)
            for off,bits in values.items():
                pages[(start+off)//4096] |= bits
            enriched[i] = {max(0,page*4096-start):tags(bits) for page,bits in pages.items()}
    return enriched, activity


here = Path(__file__).resolve().parent
desktop = runpy.run_path(str(here/'desktop-windows251.py'))
model = desktop['model']
check = model['check']
profile = runpy.run_path(str(here.parent/'ss2-16/text-profile251.py'))


def inventory(root, mode='trial'):
    return desktop['inventory'](root/'linked',root/'desktop/profile',mode)


def validate(rows, order, blocks, phases):
    # Recompute independently from original offsets, without augmented
    # tags, including all pinned and split inputs.
    def table(sequence, width, origin):
        pages = defaultdict(int)
        pos = rows[0][0]
        for item in sequence:
            for delta, mask in blocks.get(item, {}).items():
                pages[(pos+delta-origin)//width] |= mask
            pos += rows[item][1]
        return pages.values()

    original = list(range(len(rows)))
    check(sorted(order) == original, 'not a permutation')
    before = model['pages'](rows, original, blocks, phases)
    after = model['pages'](rows, order, blocks, phases)
    for key, values in before.items():
        print(key, values, after[key])
        check(after[key][0] < values[0] and all(x <= y for x,y in
              zip(after[key], values, strict=True)), 'application regression')
    for width,origin in ((4096,0),(8192,0),(8192,4096)):
        prior, result = table(original,width,origin), table(order,width,origin)
        for size in (1,4,16,64,256,1024):
            old = new = improved = 0
            for scope in phases.values():
                first = (scope & -scope).bit_length()-1
                end = scope.bit_length()
                for start in range(first,end,size):
                    window = (1 << min(start+size,end)) - (1 << start)
                    a = sum(bool(mask & window) for mask in prior)
                    b = sum(bool(mask & window) for mask in result)
                    check(b <= a, ('window regression',width,origin,start,size,a,b))
                    old += a
                    new += b
                    improved += b < a
            print(width, origin, size, old, new, improved)


def arrange(reference, current, guest, output):
    old, names, offset, _ = inventory(reference)
    rows, keys, _, _ = inventory(current)
    tags = guest/'tags52'
    expected = runpy.run_path(str(here.parent/'ss2-16/heap-report251.py'))['phases']()[1]
    check(tags.read_text().splitlines() == [f'{i} {tag}' for i,tag in
          enumerate(expected,1)], 'unexpected operations')
    verified, groups = model['windows']['read'](
        reference/'linked/trial/soffice.bin',guest/'blocks52',guest/'visits327',tags)
    raw, _, phases = model['masks'](old,offset,verified,groups)
    check(set(phases) == set(range(1,32)), 'missing operations')
    # A matching selector and size are a prediction only. Never treat a
    # transferred profile as an execution measurement of the new image.
    lookup = {key:i for i,key in enumerate(keys)}
    blocks = {}
    for i, values in raw.items():
        j = lookup.get(names[i])
        if j is not None and old[i][1] == rows[j][1]:
            blocks[j] = values
    print('matched',len(blocks),'of',len(raw),'observed inputs')
    plan, tail = desktop['place']['plan'](current/'desktop/profile/order.ld')
    idx = {key:i for i,key in enumerate(plan)}
    check(len(idx) == len(plan), 'ambiguous selectors')
    active = [idx[key] for key in keys if key in idx]
    check(active == sorted(active), 'unexpected input order')
    fixed = {i for i,key in enumerate(keys) if key not in idx}
    enriched, activity = augment(rows, blocks, phases)
    order = list(range(len(rows)))
    for _ in range(6):
        order = refine(rows, order, activity, enriched, fixed, 3)
    # Preserve all local improvements before widening the search.
    for _ in range(3):
        candidate = refine(rows, order, activity, enriched, fixed, 3, distant=True)
        if candidate == order:
            break
        order = candidate
    # Only use unobserved inputs as space when ordering the exact profiled
    # link. A selector missing from a transferred profile may be new code.
    if reference.samefile(current):
        for distant in (False, False, True):
            order = refine(rows, order, activity, enriched, fixed, 3,
                           distant=distant, vacancies=True)
    for distant in (False, True):
        order = refine(rows, order, activity, enriched, fixed, 3,
                       distant=distant, grouped=True)
    savings = balances(rows, order, enriched, phases)
    for grouped in (False, True):
        for distant in (False, True):
            order = refine(rows, order, activity, enriched, fixed, 3,
                           distant=distant, grouped=grouped, savings=savings)
    prior = model['pages'](rows, order, blocks, phases)
    order, changes = boundaries(rows, order, blocks, phases, fixed)
    print('boundary rotations', changes, 'prior interval totals',
          {key:cost[0] for key,cost in prior.items()})
    validate(rows, order, blocks, phases)
    # Keep absent selectors in their original positions for future builds.
    for slot,item in enumerate(order):
        if item != slot:
            plan[idx[keys[slot]]] = keys[item]
    with output.open('x') as stream:
        print('.text : {',file=stream)
        for key in plan:
            print('  '+key,file=stream)
        stream.write('}'+tail)


def compare_edges(reference, before, after, guest):
    """Recount short intervals from actual linker addresses on both links."""
    image = reference/'linked/trial/soffice.bin'
    profile['verify'](guest,image)
    old, names, offset, _ = inventory(reference)
    verified, groups = model['windows']['read'](
        image,guest/'blocks52',guest/'visits327',guest/'tags52')
    raw, _, phases = model['masks'](old,offset,verified,groups)
    tags = runpy.run_path(str(here.parent/'ss2-16/heap-report251.py'))['phases']()[1]
    check((guest/'tags52').read_text().splitlines()==[f'{i} {name}' for i,name in
          enumerate(tags,1)] and set(phases)==set(range(1,32)), 'unexpected phases')

    def mapped(root):
        rows, keys, _, _ = inventory(root)
        return {k:r[:2] for k,r in zip(keys,rows,strict=True)}

    x,y = mapped(before),mapped(after)
    check({k:n for k,(_,n) in x.items()}=={k:n for k,(_,n) in y.items()},
          'different link contributions')
    matched = [i for i in raw if names[i] in x and old[i][1]==x[names[i]][1]]
    check(matched,'missing matches')
    print('matched',len(matched),'of',len(raw))
    for width,origin in ((4096,0),(8192,0),(8192,4096)):
        def replay(link):
            pages = defaultdict(int)
            for i in matched:
                addr = link[names[i]][0]
                for delta,mask in raw[i].items():
                    pages[(addr+delta-origin)//width] |= mask
            return pages.values()
        a,b = replay(x),replay(y)
        for phase,name in enumerate(tags,1):
            window = phases[phase]
            first = (window & -window).bit_length()-1
            stop = window.bit_length()
            for size in (1,4,16,64,256,1024,stop-first):
                for start in range(first,stop,size):
                    mask = (1 << min(start+size,stop)) - (1 << start)
                    check(sum(bool(bits & mask) for bits in b) <= sum(bool(bits & mask) for bits in a),
                          ('linked regression',width,origin,name,start,size))
            print(width,origin,name,*(sum((bits & window).bit_count() for bits in table)
                                     for table in (a,b)))


def refresh(reference, current, guest, output):
    # The executable that collected the trace and the link being
    # rearranged can differ. Bind each to its own evidence.
    evidence = profile['verify'](guest,reference/'linked/trial/soffice.bin')
    digest = profile['digest']
    receipt = output.with_name(output.name+'.json')
    check(not receipt.exists(), 'existing layout receipt')
    trace = {name:digest(guest/name) for name in ('blocks52','visits327','tags52')}
    old = digest(current/'desktop/profile/order.ld')
    arrange(reference,current,guest,output)
    new = digest(output)
    check(old != new, 'reused desktop order')
    with receipt.open('x') as stream:
        print(json.dumps(dict(profile=evidence,trace=trace,prior=old,selected=new,
                              grids=model['grids']),sort_keys=True),file=stream)


def check_order(old, new, receipt):
    info = json.loads(receipt.read_text())
    digest = profile['digest']
    check(tuple(info['grids']) == model['grids'], 'different page grids')
    check(info['prior'] == digest(old) and info['selected'] == digest(new)
          and info['prior'] != info['selected'], 'unmatched layout receipt')


def selectors(before, selected):
    plan = desktop['place']['plan']
    prior, tail = plan(before)
    after, rest = plan(selected)
    check(prior != after, 'reused desktop order')
    check(tail == rest and sorted(prior) == sorted(after)
          and len(set(after)) == len(after), 'changed selector set or data order')
    return prior, after


def check_selection(before, selected):
    check_order(before, selected, selected.with_name(selected.name+'.json'))
    selectors(before, selected)


def placement(old, new, selected, folder):
    # Export a small, reproducible build input instead of the full diagnostic
    # trace. Both original and reordered links must reproduce byte for byte.
    receipt = selected.with_name(selected.name+'.json')
    verify(old,new,receipt)
    check(profile['digest'](selected)==profile['digest'](new/'desktop/profile/order.ld'),
          'different placement source')
    folder.mkdir()
    for src in (selected,receipt):
        shutil.copyfile(src,folder/src.name)
    with (folder/'links.json').open('x') as stream:
        print(json.dumps({name:link_hashes(root) for name,root in
                          [('original',old),('ordered',new)]},sort_keys=True),file=stream)


def link_hashes(root):
    return {mode:profile['digest'](root/'linked'/mode/'soffice.bin')
            for mode in ('control','trial')}


def replay(work, sdk, services, folder):
    proof = json.loads((folder/'links.json').read_text())
    check(proof['original']==link_hashes(work),'wrong placement input links')
    new = work/'ordered'
    relink(work,new,sdk,services,folder/'order.ld')
    check(proof['ordered']==link_hashes(new),'wrong placement output links')
    return new


def relink(old, new, sdk, services, selected):
    # Start from the unmodified profile of the build being ordered. The
    # profiling reference can differ from that build. Do not drop any
    # original object or replace either independent control.
    before = old/'desktop/profile'
    receipt = selected.with_name(selected.name+'.json')
    check_selection(before/'order.ld', selected)
    check(not new.exists() and not new.is_symlink()
          and (not new.resolve().is_relative_to(old.resolve())
               or new.resolve() == old.resolve()/'ordered'), 'need a separate new link')
    files = runpy.run_path(str(here/'desktop-objects251.py'))['files']
    inventory_before = set(files(before))
    new.mkdir()
    target = new/'desktop/profile'
    shutil.copytree(before,target,symlinks=True)
    subprocess.run(['bash',here/'desktop-relink251.sh',old.resolve(),target.resolve(),
                    sdk.resolve(),services.resolve(),new.resolve()/'linked',selected.resolve()],
                   check=True)
    check(set(files(target)) == inventory_before, 'changed profile inventory')
    for path in inventory_before - {Path('control.sha256'), Path('order.ld')}:
        check(profile['digest'](before/path) == profile['digest'](target/path),
              'changed profile input '+str(path))
    verify(old,new,receipt)


def verify(old, new, receipt=None):
    if receipt is not None:
        check_order(old/'desktop/profile/order.ld',new/'desktop/profile/order.ld',receipt)
    prior, after = selectors(old/'desktop/profile/order.ld',new/'desktop/profile/order.ld')
    check((old/'desktop/profile/body').read_bytes() ==
          (new/'desktop/profile/body').read_bytes(), 'changed link inputs')
    expected = dict(zip(prior,after,strict=True))
    for mode in ('control','trial'):
        def read(root):
            rows,keys,_,_ = inventory(root,mode)
            elf = desktop['place']['ops']['Executable'](
                (root/'linked'/mode/'soffice.bin').read_bytes())
            return elf,{k:(r[0],r[1]) for k,r in zip(keys,rows,strict=True)}
        x,a = read(old)
        y,b = read(new)
        check([expected.get(key,key) for key in a] == list(b), 'wrong linked order')
        desktop['place']['verify_text'](x,y,a,b,lambda name:name)


if __name__ == '__main__':
    {'compare-edges':compare_edges,'arrange':arrange,'refresh':refresh,'verify':verify,'relink':relink,
     'placement':placement,'check-selection':check_selection}[sys.argv[1]](*map(Path,sys.argv[2:]))
