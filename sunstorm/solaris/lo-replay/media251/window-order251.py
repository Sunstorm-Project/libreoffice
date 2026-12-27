"""Place fixed SPARC desktop text by first entries within short execution intervals.

Only observed entries contribute to the page model. This does not model the
Solaris page replacement policy, data traffic or disk read-ahead.
"""
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path
import re
import runpy
import sys

here = Path(__file__).resolve().parent
windows = runpy.run_path(str(here.parent/'ss2-16/windows251.py'))
layout = runpy.run_path(str(here/'mapped-order251.py'))['layout']
check = windows['require']


def read_layout(elf, link):
    addr, offset, text = windows['executed']['code'](elf)
    rows = list(layout(link, addr, len(text)))
    names = [obj+'('+part+')' for _,_,obj,part in rows]
    check(len(names) == len(set(names)) and all(re.fullmatch(
        r'[/A-Za-z0-9_.+:\-]+\(\.text[.a-zA-Z0-9_$]*\)', k) for k in names),
        'ambiguous or unsafe text selector')
    check(all(a%4 == n%4 == 0 for a,n,_,_ in rows), 'unaligned SPARC code')
    return rows, names, offset-addr


def masks(rows, adjust, verified, groups):
    starts = [a+adjust for a,_,_,_ in rows]
    seen = defaultdict(int)
    phases = defaultdict(int)
    for j, (phase, keys) in enumerate(groups):
        bit = 1 << j
        phases[phase] |= bit
        for key in keys:
            seen[key] |= bit
    blocks = defaultdict(dict)
    activity = defaultdict(int)
    for key,(pos,_) in verified.items():
        # Count entry only. A TB can terminate early on faults and interrupts.
        k = bisect_right(starts, pos)-1
        check(k >= 0, 'entry before first input')
        diff = pos-starts[k]
        check(0 <= diff < rows[k][1] and diff % 4 == 0, 'bad block start')
        blocks[k][diff] = blocks[k].get(diff,0) | seen[key]
        activity[k] |= seen[key]
    return blocks, activity, phases


# One 4 KiB view and both possible page-aligned 8 KiB views. Split the
# old paired weight evenly across the two origins. This gives each view
# one vote without fitting to a particular disk run or changing the
# relative weight of individual pages versus all pairs.
grids = (4, 8, '8+4')


def score(cost):
    return sum(row[0] for row in cost.values())


def pages(rows, order, blocks, phases):
    pos = rows[0][0]
    single = defaultdict(int)
    for i in order:
        if i in blocks:
            for delta, mask in blocks[i].items():
                single[(pos+delta)//4096] |= mask
        pos += rows[i][1]
    aligned, shifted = defaultdict(int), defaultdict(int)
    for page, mask in single.items():
        aligned[page//2] |= mask
        shifted[(page+1)//2] |= mask
    result = {}
    for app, start, reopen, end in [('calc',1,9,10),('writer',11,20,22),('draw',23,30,31)]:
        scope = sum(phases[n] for n in range(start,end+1))
        for tag, table in zip(grids,(single,aligned,shifted),strict=True):
            hits = [mask & scope for mask in table.values() if mask & scope]
            result[app,tag] = (sum(h.bit_count() for h in hits), len(hits),
                sum(bool(h & phases[n]) for n in range(start,end+1) for h in hits),
                sum(bool(h & phases[start]) for h in hits),
                sum(bool(h & phases[reopen]) for h in hits))
    return result


def divide(items, activity, sizes):
    # Recursively choose an interval that partitions peers close to evenly.
    # Co-occurrence in many common windows keeps small functions together.
    if len(items) < 2:
        return items, []
    union = common = activity[items[0]]
    length = 0
    for i in items:
        union |= activity[i]
        common &= activity[i]
        length += sizes[i]
    differing = union ^ common
    if not differing or length <= 2048:
        return items, []
    # Exact counts for up to 16 distributed candidate windows.
    bits = []
    while differing:
        b = differing & -differing
        bits.append(b)
        differing ^= b
    if len(bits) > 16:
        bits = [bits[j*(len(bits)-1)//15] for j in range(16)]
    def balance(b):
        return abs(sum(1 for i in items if activity[i] & b)*2-len(items))
    pivot = min(bits,key=balance)
    left, right = [], []
    for i in items:
        (left if activity[i] & pivot else right).append(i)
    return left, right


def split(items, activity, sizes):
    pending = [items]
    result = []
    while pending:
        left, right = divide(pending.pop(), activity, sizes)
        if right:
            pending.extend((right, left))
        else:
            result.extend(left)
    return result


def candidates(rows, activity, phases):
    sizes = [n for _,n,_,_ in rows]
    cold = [i for i in range(len(rows)) if i not in activity]
    hot = sorted(activity)
    phase = {i: sum(1 << n for n in phases if phases[n]&activity[i]) for i in hot}
    bytime = lambda i: ((activity[i] & -activity[i]).bit_length(), i)
    groups = defaultdict(list)
    for i in hot:
        groups[phase[i]].append(i)
    yield 'observed', hot+cold
    yield 'entry', sorted(hot,key=bytime)+cold
    yield 'temporal', split(hot,activity,sizes)+cold
    ordered = sorted(groups, key=lambda x:(-x.bit_count(), (x & -x).bit_length(), x))
    # Reuse the same interval partitions with several boundary orders.
    # Matching phase masks belong together. At the edges between groups,
    # prefer neighbors used by the same operations.
    parts = {g:split(group,activity,sizes) for g,group in groups.items()}
    def chain(first):
        remaining = set(ordered)
        last = first
        while remaining:
            yield last
            remaining.remove(last)
            if remaining:
                last = min(remaining, key=lambda g:((g^last).bit_count(),-g.bit_count(),g))
    for tag, keys in [('operation', ordered), ('mask', sorted(groups)),
                      ('shared', chain(ordered[0])), ('startup', chain(min(groups)))]:
        yield tag, [i for g in keys for i in parts[g]]+cold
    # The observed order already groups some code by operation. Keep it
    # intact for infrequent inputs. Only subdivide the larger active groups.
    for count in (16,64,256):
        yield 'large-'+str(count), [i for g in ordered for i in
            (parts[g] if len(parts[g]) >= count else groups[g])]+cold
    # A very large text input can separate many smaller shared functions.
    # Keep its internal offsets intact and group it with other large inputs.
    small, large = [], []
    for i in hot:
        (large if sizes[i] >= 4096 else small).append(i)
    yield 'dense', split(small,activity,sizes)+sorted(large,key=bytime)+cold
    yield 'frequency', sorted(hot,key=lambda i:(-activity[i].bit_count(),bytime(i)))+cold


def arrange(elf, link, script, guest, out):
    rows, names, adjust = read_layout(elf,link)
    expected = runpy.run_path(str(here.parent/'ss2-16/heap-report251.py'))['phases']()[1]
    check((guest/'tags52').read_text().splitlines() ==
          [f'{i} {tag}' for i, tag in enumerate(expected, 1)], 'unexpected operation order')
    verified, groups = windows['read'](elf, guest/'blocks52', guest/'visits327', guest/'tags52')
    blocks, activity, phases = masks(rows,adjust,verified,groups)
    print(len(rows), 'selectors', len(activity), 'with observed entries', flush=True)
    check(all(any(phase_mask & bits for bits in activity.values())
              for n, phase_mask in phases.items() if n in (1,9,11,20,23,30))
          and {1,9,11,20,23,30} <= phases.keys(), 'missing application launch')
    original = list(range(len(rows)))
    before = pages(rows,original,blocks,phases)
    print('control',before,flush=True)
    best = None
    for tag, order in candidates(rows,activity,phases):
        check(sorted(order) == original, 'input lost or duplicated')
        cost = pages(rows,order,blocks,phases)
        print(tag,cost,flush=True)
        # Guard both launches separately as well as the aggregate interval
        # and phase counts for every application, page size and pair origin.
        if any(cost[k][i] > before[k][i] for k in cost for i in (0,2,3,4)):
            continue
        points = score(cost)
        if best is None or points < best[0]:
            best = (points,tag,order)
    check(best, 'no qualifying code placement')
    _,tag,order = best
    source = script.read_text()
    check(source.startswith('.text : {\n') and source.count('.text : {') == 1,
          'unexpected section ordering')
    _, tail = source.split('\n}',1)
    with out.open('x') as f:
        f.write('.text : {\n')
        for i in order:
            f.write('  '+names[i]+'\n')
        f.write('}'+tail)
    print('selected',tag)


if __name__ == '__main__':
    arrange(*map(Path,sys.argv[1:]))
