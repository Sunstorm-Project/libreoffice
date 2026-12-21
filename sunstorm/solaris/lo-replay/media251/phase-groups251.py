"""Exchange equal byte spans of neighboring function sections in the SPARC core."""
from collections import defaultdict, Counter
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
tools = runpy.run_path(str(here/'phase-pairs251.py'))
profile, pages, selectors, spans, functions = (
    tools[key] for key in ('profile', 'pages', 'selectors', 'spans', 'functions'))


def exchange(rows, active, script, width):
    # Only move ranges contained in one file page. Count executed symbols
    # crossing a page boundary on both sides, even if not movable.
    slots = defaultdict(list)
    for key, mask in rows.items():
        for p in spans(*key):
            slots[p].append((key, mask))
    groups = defaultdict(list)
    cover = {}
    for p, items in slots.items():
        items.sort()
        suffix = [0] * (len(items)+1)
        for j in range(len(items)-1, -1, -1):
            suffix[j] = suffix[j+1] | items[j][1]
        cover[p] = suffix[0]
        prior = 0
        for i, (key, mask) in enumerate(items):
            start = key[0]
            rest, prior = prior, prior | mask
            if key not in active or start//4096 != p:
                continue
            bits = 0
            end = start
            for j in range(i, min(i+width, len(items))):
                part, used = items[j]
                if (part[0] != end or active.get(part) != active[key]+j-i
                        or sum(part) > (p+1)*4096):
                    break
                bits |= used
                end += part[1]
                remain = rest | suffix[j+1]
                groups[end-start].append((p, bits, remain, active[key], j-i+1, start))

    # Each page participates once per pass. An interval with no unique
    # phase can still host another page's functions without extra reads.
    best = {}
    for size, choices in groups.items():
        for a in choices:
            p, bits, remain = a[:3]
            lost = bits & ~remain
            if not lost:
                continue
            for b in choices:
                q, other, rest = b[:3]
                if p == q or not lost & ~other:
                    continue
                newp, newq = remain | other, rest | bits
                # For every phase compare the number of occupied pages (0,1,2).
                if (newp & newq) & ~(cover[p] & cover[q]):
                    continue
                gain = ((cover[p] & cover[q]) & ~(newp & newq)).bit_count()
                if gain:
                    pair = min(p,q), max(p,q)
                    candidate = gain, size, a, b
                    if candidate > best.get(pair, (0,)):
                        best[pair] = candidate
    taken, changes = set(), {}
    reverse = {idx: key for key, idx in active.items()}
    moved = []
    gain = 0
    for score, size, a, b in sorted(best.values(), reverse=True):
        if a[0] in taken or b[0] in taken:
            continue
        taken.update((a[0], b[0]))
        gain += score
        for src, dst in ((a,b), (b,a)):
            i, n, start = src[3:]
            j, count, target = dst[3:]
            changes[j] = count, script[i:i+n]
            for idx in range(i, i+n):
                old = reverse[idx]
                moved.append(((target + old[0]-start, old[1]), rows.pop(old)))
    if not changes:
        return 0
    for key, mask in moved:
        if key in rows:
            raise ValueError('overlapping function')
        rows[key] = mask
    result = []
    newactive = {}
    bytext = {script[i]: key for key, i in active.items()}
    i = 0
    while i < len(script):
        n, block = changes.get(i, (1, [script[i]]))
        addr = reverse[i][0] if i in reverse else None
        for line in block:
            if line in bytext:
                length = bytext[line][1]
                newactive[addr, length] = len(result)
                addr += length
            result.append(line)
        i += n
    if len(newactive) != len(active) or newactive.keys() - rows.keys():
        raise ValueError('lost selector')
    active.clear()
    active.update(newactive)
    script[:] = result
    return gain


def run(base, trace, dest, linked=None, *, planner=exchange, passes=(8, 12, 16, 20, 24, 24, 24, 24)):
    masks = {k:int(v) for k,v in (line.split() for line in trace.read_text().splitlines())}
    if not masks or any(v <= 0 or v & ~0xfffffffe for v in masks.values()):
        raise ValueError('expected 31 phases')
    rows = profile(base/'core', masks)
    script = (base/'order.ld').read_text().splitlines(keepends=True)
    original = Counter(script)
    active = selectors(script, base/'core.map', rows)
    initial = pages(rows)
    for width in passes:
        prior = pages(rows)
        gain = planner(rows, active, script, width)
        current = pages(rows)
        if sum(prior)-sum(current) != gain or any(a>b for a,b in zip(current,prior)):
            raise ValueError('unexpected page counts')
        print(width, gain, sum(current), flush=True)
        if not gain and width == 24:
            break
    if Counter(script) != original or sum(current) >= sum(initial):
        raise ValueError('selector mismatch or no improvement')
    print('before', initial, 'after', current)
    if linked is None:
        with dest.open('x') as out:
            out.writelines(script)
        return
    if dest.read_text() != ''.join(script) or profile(linked, masks) != rows:
        raise ValueError('linked function positions differ from model')
    if selectors(script, linked.with_name('core.map'), rows) != active:
        raise ValueError('linked selectors differ from planned addresses')

    def inventory(path):
        return Counter((name, size) for name, _, size in functions(path))
    if inventory(base/'core') != inventory(linked):
        raise ValueError('function inventory changed')


if __name__ == '__main__':
    run(*map(Path, sys.argv[1:]))
