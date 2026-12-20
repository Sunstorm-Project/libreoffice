"""Trade equal-sized SPARC function sections only when phase page counts improve."""
from collections import defaultdict
from pathlib import Path
import re
import runpy
import sys

functions = runpy.run_path(str(Path(__file__).with_name('block-order251.py')))['functions']


def profile(image, masks):
    positions = defaultdict(list)
    for name, pos, size in functions(image):
        if name in masks:
            positions[pos, size].append(masks[name])
    result = {}
    for key, values in positions.items():
        mask = 0
        for value in values:
            mask |= value
        result[key] = mask
    return result


def spans(pos, size):
    return range(pos//4096, (pos+size-1)//4096+1)


def pages(rows):
    result = defaultdict(int)
    for (pos, size), mask in rows.items():
        for page in spans(pos, size):
            result[page] |= mask
    return [sum(bool(v & (1 << b)) for v in result.values()) for b in range(1, 32)]


def selectors(script, link, rows):
    # Use only explicitly ordered, single-function sections. Skip archives,
    # discarded COMDAT copies, aliases with overlapping ranges and padding.
    index = {line.strip(): i for i, line in enumerate(script) if '(.text.' in line}
    active = {}
    pending = None
    for line in link.open(errors='replace'):
        if line.startswith('.fini '):
            break
        if line.startswith(' /'):
            pending = line.strip()
        elif pending and line.startswith(' .text.'):
            part = line.split()[0]
            if not pending.endswith('('+part+')'):
                pending = None
        elif pending and line.startswith('                0x'):
            bits = line.split()
            if len(bits) == 3 and bits[1].startswith('0x') and pending.startswith(bits[2]+'('):
                key = int(bits[0], 16), int(bits[1], 16)
                if key in rows and pending in index:
                    active[key] = index[pending]
            pending = None
    if not active or len(set(active.values())) != len(active):
        raise ValueError('unmatched selector layout')
    return active


def shift(rows, active, script, budget):
    # Find a short run near the end that can move to the front without
    # adding padding. Score the actual affected interval only.
    low = min(pos for pos, _ in active)
    high = max(pos+size for pos, size in active)
    first = min(active.values())
    reverse = {i:k for k,i in active.items()}
    choices = {}
    for (pos, size), i in sorted(active.items(), reverse=True):
        if pos < high - (high-low)//8:
            break
        length = 0
        for j in range(i, min(i+20, len(script))):
            key = reverse.get(j)
            if key is None or key[0] != pos+length:
                break
            length = sum(key)-pos
            if length >= 4096:
                break
            choices.setdefault(length, (pos,i,j))
    def rank(v):
        return sum(max(0,x-y) for x,y in zip(v,budget)),sum(v)
    best = rank(pages(rows))
    choice = None
    for length, (pos,i,j) in choices.items():
        trial = {}
        for (a,z),mask in rows.items():
            if low <= a < pos:
                a += length
            elif pos <= a < pos+length:
                a += low-pos
            trial[a,z] = mask
        score = rank(pages(trial))
        if score < best:
            best, choice = score, (length,pos,i,j,trial)
    if choice is None:
        return 0
    length,pos,i,j,trial = choice
    script[first:j+1] = script[i:j+1]+script[first:i]
    rows.clear()
    rows.update(trial)
    old = active.copy()
    active.clear()
    for (a,z),idx in old.items():
        if first <= idx < i:
            a, idx = a+length, idx+j-i+1
        elif i <= idx <= j:
            a, idx = a+low-pos, idx+first-i
        active[a,z] = idx
    print('shift', length, best, flush=True)
    return 1


def rotate(rows, active, script, budget):
    # Reorder contiguous runs without shifting either endpoint. Account
    # for overlapping symbols and all other occupants of boundary pages.
    slots = defaultdict(dict)
    for k, mask in rows.items():
        for p in spans(*k):
            slots[p][k] = mask
    runs = []
    for k in sorted(active):
        if (not runs or sum(runs[-1][-1]) != k[0]
                or active[runs[-1][-1]]+1 != active[k]):
            runs.append([])
        runs[-1].append(k)
    changes = 0
    total = pages(rows)
    for run in runs:
        if len(run) < 2 or run[0][0]//4096 == (sum(run[-1])-1)//4096:
            continue
        for start in range(0, len(run), 64):
            keys = run[start:start+64]
            left = keys[0][0]
            right = sum(keys[-1])
            scope = range(left//4096, (right-1)//4096+1)
            if len(scope) == 1:
                continue
            remaining = {}
            for p in scope:
                remaining[p] = 0
                for k, mask in slots[p].items():
                    if k not in active or not left <= k[0] < right:
                        remaining[p] |= mask
            def cost(seq):
                at = left
                masks = remaining.copy()
                for k in seq:
                    for p in spans(at, k[1]):
                        masks[p] |= rows[k]
                    at += k[1]
                return [sum(bool(m & (1 << b)) for m in masks.values()) for b in range(1, 32)]
            before = cost(keys)
            def rank(score):
                harms = [max(0, t + x - y - cap) for t,x,y,cap in zip(total,score,before,budget)]
                return sum(harms), sum(score)
            best = rank(before)
            choice = None
            for i in range(1, len(keys)):
                seq = keys[i:]+keys[:i]
                score = cost(seq)
                if sum(score) <= sum(before) and rank(score) < best:
                    best, choice, selected = rank(score), seq, score
            if choice:
                total = [t + x - y for t,x,y in zip(total,selected,before)]
                values = [(k[1], rows[k], script[active[k]]) for k in choice]
                first = active[keys[0]]
                for k in keys:
                    del rows[k], active[k]
                    for p in spans(*k):
                        del slots[p][k]
                for i, (size, mask, line) in enumerate(values, first):
                    k = left, size
                    if k in rows:
                        raise ValueError('overlapping function')
                    rows[k], active[k], script[i] = mask, i, line
                    for p in spans(*k):
                        slots[p][k] = mask
                    left += size
                changes += 1
    return changes


def improve(rows, active, script):
    slots = defaultdict(dict)
    sizes = defaultdict(list)
    for key, mask in sorted(rows.items()):
        for page in spans(*key):
            slots[page][key] = mask
        if key in active:
            sizes[key[1]].append(key)
    def unique(key):
        counts = []
        for page in spans(*key):
            others = 0
            for k, m in slots[page].items():
                if key != k:
                    others |= m
            counts.append(others)
        return counts

    swaps = 0
    for sweep in range(4):
        changed = 0
        for keys in sizes.values():
            for a in keys:
                ma = rows[a]
                pa = unique(a)
                if not any(ma & ~v for v in pa):
                    continue
                best = 0
                for b in keys:
                    mb = rows[b]
                    if ma == mb or abs(a[0]-b[0]) < 4096+a[1]:
                        continue
                    pb = unique(b)
                    # Compare the count of touched pages for each changed
                    # phase. A move across a boundary may touch two pages.
                    gain = 0
                    bits = ma ^ mb
                    while bits:
                        bit = bits & -bits
                        bits -= bit
                        diff = sum(not (v & bit) for v in pa) - sum(not (v & bit) for v in pb)
                        if mb & bit:
                            diff = -diff
                        if diff < 0:
                            break
                        gain += diff
                    else:
                        if gain > best:
                            best, winner = gain, b
                if best:
                    b = winner
                    i, j = active[a], active[b]
                    script[i], script[j] = script[j], script[i]
                    rows[a], rows[b] = rows[b], rows[a]
                    for key in (a,b):
                        for page in spans(*key):
                            slots[page][key] = rows[key]
                    changed += 1
        swaps += changed
        if not changed:
            break
    return swaps


def run(base, trace, output, reference, linked=None):
    if base.is_dir():
        image, layout, order = base/'core', base/'core.map', base/'order.ld'
    else:
        image = base
        layout = base.with_name(base.name+'.layout')
        order = base.with_name(base.name+'.ld')
    masks = {name: int(mask) for name, mask in (s.split() for s in trace.read_text().splitlines())}
    if not masks or any(v <= 0 or v & ~0xfffffffe for v in masks.values()):
        raise ValueError('expected 31-phase profile')
    rows = profile(image, masks)
    script = order.read_text().splitlines(keepends=True)
    original = sorted(script)
    active = selectors(script, layout, rows)
    before = pages(rows)
    budget = pages(profile(reference, masks))
    n = shift(rows, active, script, budget)
    n += rotate(rows, active, script, budget) + improve(rows, active, script)
    after = pages(rows)
    if sorted(script) != original:
        raise ValueError('link selectors changed')
    if not n or sum(after) >= sum(before) or any(x > y for x,y in zip(after,budget)):
        raise ValueError('phase regression or no changes')
    print(len(active), n, sum(before), sum(after), after, flush=True)
    if linked is None:
        output.write_text(''.join(script))
        return
    if output.read_text() != ''.join(script) or profile(linked, masks) != rows:
        raise ValueError('linked positions differ from plan')
    def inventory(path):
        return sorted((name, size) for name, _, size in functions(path) if name in masks)
    if inventory(linked) != inventory(image):
        raise ValueError('profiled function inventory changed')
    if {n for n, _ in inventory(linked)} != {n for n, _ in inventory(reference)}:
        raise ValueError('profiled names differ from reference')
    print('verified linked profile and function inventory')


if __name__ == '__main__':
    if sys.argv[1:2] == ['modules']:
        mode, profiles, writer, calc, draw, destination = sys.argv[2:]
        if mode not in ('prepare', 'verify'):
            raise ValueError('expected prepare or verify')
        for name, folder in zip(('libswlo.so', 'libsclo.so', 'libsdlo.so'), (writer, calc, draw)):
            image = Path(folder)/name
            target = Path(destination)/name
            if image.resolve() == target.resolve():
                raise ValueError('use a separate module link directory')
            print(name, flush=True)
            run(image, Path(profiles)/(name+'.tsv'), Path(destination)/(name+'.ld'),
                image, target if mode == 'verify' else None)
    else:
        run(*map(Path, sys.argv[1:]))
