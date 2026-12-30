"""Cluster desktop name reads outside all modeled lookup prefixes."""
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import runpy
import struct
import sys

here = Path(__file__).resolve().parent
probes = runpy.run_path(str(here/'resident-probes251.py'))
lookup = probes['lookup']
check = probes['check']
profile = runpy.run_path(str(here.parent/'ss2-16/desktop-words251.py'))
model = runpy.run_path(str(here/'window-order251.py'))


def words(elf, groups):
    # A word may contain the tail and start of two adjacent names. Carry
    # all its bytes with the corresponding string, including the terminator.
    start = elf.ss[3]
    end = start+len(elf.t)
    active = defaultdict(int)
    phases = defaultdict(int)
    for j,(phase,items) in enumerate(groups):
        bit = 1 << j
        phases[phase] |= bit
        for addr in items:
            if start <= addr < end:
                active[addr-start] |= bit
    roots = [0]+[i+1 for i,x in enumerate(elf.t[:-1]) if not x]
    seen = defaultdict(int)
    ranges = defaultdict(list)
    for pos,bits in active.items():
        lo = pos
        while lo < min(pos+4,len(elf.t)):
            base = roots[bisect_right(roots,lo)-1]
            stop = min(pos+4,elf.t.index(0,lo)+1)
            ranges[base].append((lo-base,stop-base-1,bits))
            seen[base] |= bits
            lo = stop
    first = {}
    masks = {}
    for i,sym in enumerate(elf.sy):
        base = roots[bisect_right(roots,sym[0])-1]
        if base in seen:
            first.setdefault(base,(i,sym[0]-base))
            masks[i] = seen[base]
    check(masks,'no symbol reads')
    return masks,first,phases,ranges


def visits(elf, first, phases, ranges):
    located = {}
    for root,reads in ranges.items():
        dest = root
        if root in first:
            i,offset = first[root]
            dest = elf.sy[i][0]-offset
        for low,high,bits in reads:
            for pos in (low,high):
                key = dest+pos
                located[key] = located.get(key,0)|bits
    return model['pages']([(elf.ss[3],len(elf.t),None,None)],[0],{0:located},phases)


def prefix(elf,runs):
    # Keep names used in static requests in their original order. Include
    # every probed chain entry, even if the search found no definition.
    used = {*elf.now,*elf.plt,elf.ds[7]-1}
    for run in runs.values():
        used.update(lookup['walk'](elf,run))
    return max(used)+1


def orders(elf,limit,masks,phases):
    rows = [(0,len(name)+1,None,None) for name in elf.names[limit:]]
    for level in (1,2,4):
        active = {i-limit:bits for i,bits in masks.items()
                  if i >= limit and bits.bit_count() >= level}
        if active:
            for tag,order in model['candidates'](rows,active,phases):
                yield tag,level,[*range(limit),*(limit+i for i in order)]


def validate(table,other):
    check(table.keys()==other.keys() and all(x<=y for k in table for x,y in
          zip(other[k],table[k],strict=True)), 'lookup cost increased')


def apply(elf,order,limit):
    check(limit<len(elf.sy) and order[:limit]==list(range(limit)) and
          sorted(order)==list(range(len(elf.sy))), 'invalid name order')
    after = elf.pack({i:-j for j,i in enumerate(order)})
    check(after.sy[:limit]==elf.sy[:limit], 'static name displaced')
    return after


def plan(elf,program,groups):
    masks,first,phases,ranges = words(elf,groups)
    base = visits(elf,first,phases,ranges)
    print(len(masks),'observed names, control',base,flush=True)
    runs = probes['streams'](program,elf)
    limit = prefix(elf,runs)
    print('protected prefix',limit,flush=True)
    best = model['score'](base)
    result = None
    seen = set()
    for tag,level,order in orders(elf,limit,masks,phases):
        key = tuple(order[limit:])
        if key in seen:
            continue
        seen.add(key)
        after = apply(elf,order,limit)
        cost = visits(after,first,phases,ranges)
        score = model['score'](cost)
        if score >= best or any(x>y for k in cost for x,y in zip(cost[k],base[k],strict=True)):
            continue
        print(tag,level,score,flush=True)
        best,result = score,(tag,level,order,cost)
    check(result,'no qualifying name layout')
    tag,level,order,cost = result
    validate(base,cost)
    print('selected',tag,level,cost)
    return order


def match(source,elf):
    # A new constant layout can change symbol values, never name offsets,
    # code addresses, lookup chains, versions or relocation requests.
    check(source.sec==elf.sec and source.names==elf.names and
          all(a[:1]+a[2:]==b[:1]+b[2:] for a,b in zip(source.sy,elf.sy,strict=True)) and
          all(source.bytes(s)==elf.bytes(s) for s in (
              '.hash','.dynstr','.gnu.version','.gnu.version_r','.rela.dyn','.rela.plt','.dynamic'))
          and probes['stage']['targets'](source)==probes['stage']['targets'](elf),
          'unmatched desktop profile')


def place(elf,runs,path):
    lines = path.read_text().splitlines()
    check(lines and lines[0]==sha256(elf.b).hexdigest(), 'wrong desktop name control')
    order = [int(x) for x in lines[2:]]
    after = apply(elf,order,prefix(elf,runs))
    check(sha256(after.b).hexdigest()==lines[1] and after.t!=elf.t,
          'wrong desktop name result')
    validate(probes['measure'](elf,runs),probes['measure'](after,runs))
    print(sum(x!=y for x,y in zip(elf.sy,after.sy,strict=True)),
          'name offsets moved, all static costs checked')
    return after


def record_activity(source, groups, elf):
    # Read the historical object with its own virtual addresses. Associate
    # each 16-byte record and the corresponding SysV chain word with the
    # complete spelling. Bucket heads have fixed addresses and never move.
    def directory(obj):
        names = {n:i for i,n in enumerate(obj.names) if n}
        check(len(names) == len(obj.sy)-1 and not obj.names[0],
              'ambiguous desktop symbol')
        return names

    current = directory(elf)
    index = {i:current[n] for n,i in directory(source).items() if n in current}
    probes['stage']['index']['index'](source)
    symbols = source.ds[3]
    chains = source.sec['.hash'][3]+8+4*source.word(source.sec['.hash'][4])
    active = defaultdict(int)
    for j,(_,items) in enumerate(groups):
        bit = 1 << j
        for pos in items:
            if symbols <= pos < symbols+source.ds[5]:
                i,delta = divmod(pos-symbols,16)
            elif chains <= pos < chains+4*len(source.sy):
                i,delta = (pos-chains)//4,16
            else:
                continue
            if i in index:
                active[index[i],delta] |= bit
    check(active, 'missing desktop record reads')
    return active


def record_visits(elf, active, phases, order):
    inverse = {old:new for new,old in enumerate(order)}
    symbols = elf.ds[3]
    chains = elf.sec['.hash'][3]+8+4*elf.word(elf.sec['.hash'][4])
    entries = {}
    for (i,delta),bits in active.items():
        j = inverse[i]
        pos = chains+4*j if delta == 16 else symbols+16*j+delta
        entries[pos] = bits
    return model['pages']([(0,len(elf.b),None,None)],[0],{0:entries},phases)


def cluster_records(elf, order, active, groups, pinned):
    # Move a whole record only within its existing SysV chain and
    # version pages. Leave split records and every protected probe in
    # place. Each remaining record fits a single 4 KiB page.
    chain = elf.sec['.hash'][3]+8+4*elf.word(elf.sec['.hash'][4])
    version = elf.sec['.gnu.version'][3]
    masks = defaultdict(int)
    for (i,delta),bits in active.items():
        if delta != 16:
            masks[i] |= bits
    masks = group_masks(masks,groups)
    members = defaultdict(dict)
    slots = defaultdict(list)
    result = list(order)
    for j,i in enumerate(order):
        start = elf.ds[3]+16*j
        page = start//4096
        if (start+15)//4096 == page:
            members[page][i] = masks.get(i,0)
            if j >= elf.ds[7] and i not in pinned:
                slots[(chain+4*j)//4096,(version+2*j)//4096].append((j,page))
    swaps = exchange(result,slots,members,masks)
    check(all(i==result[j] for j,i in enumerate(order) if i in pinned),
          'displaced protected record')
    print('desktop record exchanges',swaps)
    return result


def service_records(elf, records, priority, active, phases, runs, groups):
    # Fixed PLT clients normally need only the first two request lists.
    # Give the remaining service probes precedence over full PLT binding.
    # Include unsuccessful probes, without changing any chain's order.
    pending, complete = records
    front = dict.fromkeys(pending)
    tail = {}
    for i,(group,_) in priority.items():
        if group < 3:
            front[i] = None
        else:
            tail[i] = None
    original = range(len(elf.sy))
    tail.update(dict.fromkeys(complete))
    tail.update(dict.fromkeys(original))
    masks = defaultdict(int)
    for (i,_),bits in active.items():
        masks[i] |= bits
    # The pinned SS2 workload has 907 intervals. A stable split at 14
    # keeps frequently revisited records together within the cold tail.
    prior = list(front) + sorted((i for i in tail if i not in front),
                                 key=lambda i:masks[i].bit_count() < 14)
    pinned = fixed_probes(elf,complete,runs)
    order = cluster_records(elf,prior,active,groups,pinned)
    validate(record_visits(elf,active,phases,prior),record_visits(elf,active,phases,order))
    result,inverse = lookup['permute'](elf,order)
    check(result.b != elf.b and lookup['permute'](result,inverse)[0].b == elf.b,
          'desktop record round trip')
    check(probes['stage']['targets'](elf) == probes['stage']['targets'](result),
          'fixed desktop destinations changed')
    validate(probes['measure'](elf,runs),probes['measure'](result,runs))
    before,after = [record_visits(elf,active,phases,o) for o in (original,order)]
    validate(before,after)
    check(all(after[k][0] < v[0] for k,v in before.items()), 'no desktop record gain')
    print('matched desktop records',len({i for i,_ in active}),'before',before,'after',after)
    return result


def service_reads(elf, path, records=False):
    # Only the reference desktop owns these addresses. Match entire pool
    # strings by spelling, never by old index, layout or shared suffix.
    check(sha256((path/'reads329').read_bytes()).hexdigest() ==
          '167785b5dce68b5cc3fa212fd4f32a253df1dd92f4a560d869147b86dd0f3cde',
          'wrong SS2 service trace')
    source, groups = profile['read'](path/'soffice.bin', path)
    _, first, phases, ranges = words(source, groups)
    indices = {n:i for i,n in enumerate(elf.names) if n}
    check(len(indices) == sum(bool(n) for n in elf.names), 'ambiguous service symbol')
    matched, active = {}, {}
    for root,(old,delta) in first.items():
        i = indices.get(source.names[old])
        if delta or i is None:
            continue
        off = elf.sy[i][0]
        if off and not elf.t[off-1]:
            matched[root] = (i,0)
            mask = 0
            for _,_,bits in ranges[root]:
                mask |= bits
            active[i] = mask
    check(active, 'missing service reads')
    data = matched, phases, {k:ranges[k] for k in matched}, active
    return (*data, record_activity(source,groups,elf)) if records else data


def fixed_probes(elf, protected, runs):
    # Keep the desktop and editor lookups, including negative probes.
    pinned = set(protected) | elf.now | elf.plt
    for names in runs.values():
        pinned.update(lookup['walk'](elf,names))
    return pinned


def cluster_service_names(elf, protected, runs, active):
    pinned = fixed_probes(elf,protected,runs)
    users = defaultdict(list)
    for i,sym in enumerate(elf.sy):
        start = sym[0]
        root = elf.t.rfind(b'\0',0,start)+1
        users[root].append(i)
    fixed = {elf.t.rfind(b'\0',0,x)+1 for x in elf.pinned()}
    slots = defaultdict(list)
    order = sorted(range(len(elf.sy)),key=lambda i:elf.sy[i][0])
    positions = {i:j for j,i in enumerate(order)}
    segment = 0
    start = 0
    while start < len(elf.t):
        end = elf.t.index(0,start)+1
        entries = users[start]
        if not entries or start in fixed:
            segment += 1
        elif len(entries)==1:
            i = entries[0]
            lo = (elf.ss[3]+start)//4096
            if (i not in pinned and elf.sy[i][0]==start and
                    lo == (elf.ss[3]+end-1)//4096):
                slots[segment,end-start].append((positions[i],lo))
        start = end
    # Count single-page names only. Straddling names stay fixed. An
    # exchange can retire those visits only when its replacement does
    # not require them. Never expand either page's interval set.
    members = defaultdict(dict)
    for i,mask in active.items():
        pos = elf.ss[3]+elf.sy[i][0]
        if pos//4096 == (pos+len(elf.names[i]))//4096:
            members[pos//4096][i] = mask

    print('service name exchanges',exchange(order,slots,members,active))
    result = elf.pack({i:-j for j,i in enumerate(order)})
    check(all(elf.sy[i]==result.sy[i] for i in pinned),'moved a protected lookup')
    return result


def exchange(order, slots, members, active):
    # Slot groups enforce type-specific restrictions. Only accept
    # exchanges that retire visits without adding a page to any group.
    page = {}
    def update(p):
        seen = repeated = 0
        for bits in members[p].values():
            repeated |= seen & bits
            seen |= bits
        page[p] = seen
        unique[p] = seen & ~repeated

    unique = {}
    for p in members:
        update(p)

    def retired(p, lost):
        # A removed visit also disappears from either adjacent pair
        # unless the neighboring page still needs the same interval.
        # The two sides of an exchange lose disjoint sets of intervals.
        return (lost.bit_count() + (lost & ~page.get(p-1,0)).bit_count()
                + (lost & ~page.get(p+1,0)).bit_count())

    swaps = 0
    for group in slots.values():
        for a,(u,p) in enumerate(group):
            i = order[u]
            own = active.get(i,0)
            best = 0
            for b in range(a+1,len(group)):
                v,q = group[b]
                j = order[v]
                other = active.get(j,0)
                if p == q or own == other or own & ~page.get(q,0) or other & ~page.get(p,0):
                    continue
                gain = (retired(p, own & unique.get(p,0) & ~other) +
                        retired(q, other & unique.get(q,0) & ~own))
                if gain > best:
                    best,choice = gain,b
            if best:
                v,q = group[choice]
                j = order[v]
                order[u],order[v] = j,i
                for dest,old,new in ((p,i,j),(q,j,i)):
                    members[dest].pop(old,None)
                    members[dest][new] = active.get(new,0)
                    update(dest)
                swaps += 1
    return swaps


def relocation_lookups(elf, paths, local=None):
    # A library definition can also resolve to a desktop definition.
    # Model each allocated relocation section independently, including
    # misses. Use the same SysV probe semantics as the import model.
    probe = lookup['probe_table'](elf)
    for name,path in paths:
        image = probes['stage']['Elf'](path.read_bytes())
        removed = local(name,image) if local else {}
        for section, header in image.sec.items():
            if header[1] != 4 or not header[2] & 2:
                continue
            check(header[9] == 12 and header[6] == list(image.sec).index('.dynsym')
                  and header[5] % 12 == 0, ('unexpected relocations', name, section))
            symbols = {info >> 8 for addr,info,_ in struct.iter_unpack('>III',image.bytes(section))
                       if info >> 8 and (section != '.rela.dyn' or addr not in removed)}
            if symbols:
                check(max(symbols) < len(image.names), ('invalid relocation symbol', name, section))
                keys = (image.names[i] for i in symbols)
                yield (name, section), set(probe(keys))


def native_lookups(elf, sdk):
    paths = {}
    for name in ('libXm.so.3', 'libX11.so.4', 'libXt.so.4', 'libc.so.1',
                 'libnsl.so.1', 'libsocket.so.1', 'libm.so.1'):
        path = next((p/name for p in sdk if (p/name).is_file()), None)
        check(path is not None, ('missing native lookup input', name))
        paths[name] = path
    seen = set()
    for key, indices in relocation_lookups(elf,paths.items()):
        seen.add(key[0])
        yield key, indices
    check(seen == paths.keys(), ('no native lookup inputs', paths.keys()-seen))


def client_lookups(elf, program, local=None):
    paths = {p.name:p for p in sorted(program.glob('*.so*'))
             if p.is_file() and not p.is_symlink()}
    launcher = program.parent.parent/'pipewake/libuno_sal.so.3'
    check(launcher.is_file() and {launcher.name,*probes['apps']} <= paths.keys(),
          'incomplete suite lookup inputs')
    paths['pipewake/'+launcher.name] = launcher
    return dict(relocation_lookups(elf,paths.items(),local))


def installed_lookups(elf, program, sdk):
    # The last class pass removes some, but not all, defined references.
    # Group by surviving symbol, even when only one slot still needs it.
    local = runpy.run_path(str(here/'local-classes251.py'))
    _, cohort, private = local['owners'](program.parents[1],sdk)
    def removed(name, image):
        return local['eligible'](image,private,name)[1] if name in cohort else {}
    return client_lookups(elf,program,removed)


def native_pages(elf, groups):
    result = {}
    for key, indices in groups.items():
        for width, offset in ((4096,0),(8192,0),(8192,4096)):
            pages = set()
            for i in indices:
                start = elf.ss[3]+elf.sy[i][0]+offset
                pages.update(range(start//width,(start+len(elf.names[i]))//width+1))
            result[key,width,offset] = pages
    return result


def group_masks(active, groups):
    # Keep recorded intervals and relocation sections in disjoint bits.
    masks = active.copy()
    first = max(mask.bit_length() for mask in active.values())
    for n,indices in enumerate(groups,first):
        for i in indices:
            masks[i] = masks.get(i,0) | (1 << n)
    return masks


def cluster_groups(elf, protected, runs, active, groups, label, preserve=None):
    preserve = preserve or {}
    masks = group_masks(active,[*preserve.values(),*groups.values()])
    result = cluster_service_names(elf,protected,runs,masks)
    check(not preserve.keys() & groups.keys(), 'ambiguous relocation group')
    before,after = [native_pages(image,{**preserve,**groups}) for image in (elf,result)]
    check(all(after[k] <= before[k] for k in before), ('expanded lookup footprint', label))
    for size,bias in ((4096,0),(8192,0),(8192,4096)):
        old,new = [sum(len(pages[k,size,bias]) for k in groups) for pages in (before,after)]
        check(new < old, ('no name locality gain', label,size,bias))
        print(label,'lookup pages',size,bias,old,new)
    return result


def cluster_native(elf, protected, runs, active, sdk):
    return cluster_groups(elf,protected,runs,active,dict(native_lookups(elf,sdk)),'native')


def client_groups(elf, sdk, program):
    preserve = dict(native_lookups(elf,sdk))
    preserve.update({('shared',*key):ids for key,ids in client_lookups(elf,program).items()})
    return installed_lookups(elf,program,sdk),preserve


def cluster_clients(elf, protected, runs, active, sdk, program):
    groups,preserve = client_groups(elf,sdk,program)
    return cluster_groups(elf,protected,runs,active,groups,'suite',preserve)


def service_names(program, elf, protected, path, records=None, *, sdk):
    # The final editor and desktop requests own the prefix. This includes
    # unsuccessful probes and the complete eager-binding alternative.
    limit = max(elf.sy[i][0] for i in protected)
    matched, phases, ranges, active, *history = service_reads(elf,path,records is not None)
    starts = [phases[n] for n in (1,9,11,20,23,30)]
    runs = probes['streams'](program,elf)
    priority = {}
    for group,key in enumerate(('common','calls','optional','optional-calls')):
        for i in lookup['walk'](elf,runs[key]):
            priority.setdefault(i,(group,len(priority)))

    def rank(i):
        offset = elf.sy[i][0]
        if offset <= limit:
            return 0,0,offset
        group,order = priority.get(i,(4,0))
        if group < 2:
            return 1,group,order
        mask = active.get(i,0)
        shared = all(mask & launch for launch in starts)
        if group == 4:
            order = -mask.bit_count()
        elif group == 3 and shared and offset < limit+window:
            # Keep a prefix of the prior order for common
            # negative probes also reached by optional call sequences.
            order = -1
        return 2 if shared else 3,group,order

    # A removed import shifts the end of the protected string prefix.
    # Price whole-page windows against this link, retaining the historic
    # 16-page layout when valid. No editor lookup or interval can regress.
    original = sorted(range(len(elf.sy)),key=lambda i:elf.sy[i][0])
    baseline = probes['measure'](elf,runs)
    before = visits(elf,matched,phases,ranges)
    seen = set()
    for pages in sorted(range(33),key=lambda n:abs(n-16)):
        window = pages*4096
        order = tuple(sorted(original,key=rank))
        if order in seen:
            continue
        seen.add(order)
        trial = elf.pack({i:-j for j,i in enumerate(order)})
        check(all(elf.sy[i] == trial.sy[i] for i in protected),'displaced editor name')
        costs = probes['measure'](trial,runs)
        after = visits(trial,matched,phases,ranges)
        penalties = [(k,j,x,y) for prior,current in ((baseline,costs),(before,after))
                     for k in prior for j,(x,y) in enumerate(zip(prior[k],current[k],strict=True))
                     if y>x]
        if penalties or not all(after[k][0] < v[0] for k,v in before.items()):
            print('rejected service window',pages,penalties[:4],flush=True)
            continue
        print('service name window',pages,'pages',flush=True)
        break
    else:
        raise ValueError('no service name window satisfies lookup and interval limits')
    check(trial.b != elf.b, 'unchanged service layout')
    validate(baseline,costs)
    validate(before,after)
    check(all(after[k][0] < v[0] for k,v in before.items()), 'no service locality gain')
    print('matched service names',len(active),'before',before,'after',after)
    if records is not None:
        grouped = cluster_service_names(trial,protected,runs,active)
        clustered = visits(grouped,matched,phases,ranges)
        validate(after,clustered)
        print('clustered service visits',clustered)
        native = cluster_native(grouped,protected,runs,active,sdk)
        validate(clustered,visits(native,matched,phases,ranges))
        groups,preserve = client_groups(native,sdk,program)
        clients = cluster_groups(native,protected,runs,active,groups,'suite',preserve)
        validate(visits(native,matched,phases,ranges),visits(clients,matched,phases,ranges))
        return service_records(clients,records,priority,history[0],phases,runs,
                               [*preserve.values(),*groups.values()])
    return trial


def generate(program,source,guest,path):
    reference,groups = profile['read'](source,guest)
    elf = probes['stage']['Executable']((program/'soffice.bin').read_bytes())
    match(reference,elf)
    order = plan(elf,program,groups)
    runs = probes['streams'](program,elf)
    after = apply(elf,order,prefix(elf,runs))
    with path.open('x') as out:
        print(sha256(elf.b).hexdigest(),sha256(after.b).hexdigest(),*order,sep='\n',file=out)
    check(place(elf,runs,path).b==after.b, 'name replay differs')


def rebind(prior, order, current, output, *, cache=False, providers=None, same_symbols=False, metadata_slots=False, script_runs=False, model_flags=False):
    # Retain the relative order of surviving spellings outside the new
    # lookup prefix. Check the old profile and both executable digests.
    def load(program):
        image = probes['stage']['Executable']((program/'soffice.bin').read_bytes())
        return image, probes['streams'](program, image)

    before, original = load(prior)
    place(before, original, order)
    after, runs = load(current)
    check(sum((cache, same_symbols, metadata_slots, script_runs, model_flags)) <= 1, 'conflicting desktop transitions')
    if cache:
        def records(exe):
            return Counter((n.decode(),row[3],row[4],bool(row[5]),probes['stage']['version'](exe,i))
                           for i,(n,row) in enumerate(zip(exe.names,exe.sy,strict=True)))
        a,b = records(before),records(after)
        if providers:
            # The original cache transition must still match the unsplit
            # executable. Only the separately audited link can change it.
            check(b == records(probes['stage']['Executable'](
                  (providers.source/'soffice.bin').read_bytes())), 'provider symbol drift')
            b = records(probes['stage']['Executable'](providers.control.read_bytes()))
        def changes(delta, imports):
            names = {key[0] for key in delta if key[3]}
            check(delta == Counter((n,34,0,True,1) for n in names)
                  + Counter((n,18,0,False,1) for n in imports), 'unexpected cache symbol transition')
            return names
        lost = changes(a-b, {'FcGetLangs','FcStrSetDestroy','FcStrSetMember','FcPatternDuplicate'})
        imports = {'FcPatternGet','FcPatternAdd'}
        if b'execAdvice251 %lu' in after.b:
            imports.add('madvise')
        if b'SST251_DEP_RANDOM' in after.b:
            imports.update(('dladdr','dlclose','strrchr'))
        gained = changes(b-a, imports)
        probes['stage']['cache_exports'](lost,gained)
    elif script_runs:
        probes['stage']['script_transition'](before,after)
    else:
        expected = 'metadata_exports' if metadata_slots else 'word_exports'
        removed = set() if same_symbols else {
            name.encode() for name in probes['stage'][expected]()}
        if model_flags:
            removed = {probes['stage']['model_find'].encode()}
        for image in (before, after):
            for i, (name, row) in enumerate(zip(image.names, image.sy, strict=True)):
                if name in removed:
                    check(row[3:5] == (0x22, 0) and row[5] != 0 and
                          probes['stage']['version'](image, i) == 1, 'unexpected template binding')
        check(Counter(before.names) == Counter(after.names) + Counter(removed) and
              removed.isdisjoint(after.names), 'unexpected desktop spelling change')
    limit = prefix(after, runs)
    tail = {after.names[i]: i for i in range(limit, len(after.names))}
    check(len(tail) == len(after.names)-limit, 'ambiguous desktop spelling')
    indices = list(range(limit))
    for old in order.read_text().splitlines()[2:]:
        name = before.names[int(old)]
        if name in tail:
            indices.append(tail.pop(name))
    if cache:
        if providers:
            gained.update(n[0] for n in records(after)-b)
        check(tail.keys() <= {n.encode() for n in gained}, 'unreviewed cache tail')
        indices.extend(sorted(tail.values()))
    else:
        check(not tail, 'missing desktop names')
    result = apply(after, indices, limit)
    validate(probes['measure'](after, runs), probes['measure'](result, runs))
    with output.open('x') as out:
        print(sha256(after.b).hexdigest(), sha256(result.b).hexdigest(), *indices, sep='\n', file=out)
    check(place(after, runs, output).b == result.b, 'desktop replay differs')


if __name__ == '__main__':
    if sys.argv[1:2] in (['rebind'], ['refresh'], ['metadata'], ['scripts'], ['model']):
        rebind(*map(Path, sys.argv[2:]), same_symbols=sys.argv[1] == 'refresh',
               metadata_slots=sys.argv[1] == 'metadata', script_runs=sys.argv[1] == 'scripts',
               model_flags=sys.argv[1] == 'model')
    else:
        generate(*map(Path,sys.argv[1:]))
