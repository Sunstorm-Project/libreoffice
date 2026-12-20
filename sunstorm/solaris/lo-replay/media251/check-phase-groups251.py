"""Check group exchange invariants on synthetic file pages."""
from pathlib import Path
import runpy
import random

tools = runpy.run_path(str(Path(__file__).with_name('phase-groups251.py')))
exchange, pages = tools['exchange'], tools['pages']


def exercise(groups, extra, width=8):
    rows, active, script, symbols = dict(extra), {}, [], {}
    before = []
    for page, group in enumerate(groups):
        pos = page*4096
        for size, mask in group:
            key = pos, size
            index = len(script)
            symbol = 'function%d' % index
            symbols[symbol] = size, mask
            active[key] = index
            script.append(symbol)
            rows[key] = mask
            pos += size
        before.append(pos)
        script.append(None)
    original = pages(rows)
    gain = exchange(rows, active, script, width)
    if sum(original)-sum(pages(rows)) != gain or any(
            a > b for a,b in zip(pages(rows), original)):
        raise ValueError('phase regression')
    page = pos = 0
    expected = dict(extra)
    seen = set()
    for index, symbol in enumerate(script):
        if symbol is None:
            if pos != before[page]:
                raise ValueError('page endpoint changed')
            page += 1
            pos = page*4096
            continue
        size, mask = symbols[symbol]
        if active[pos, size] != index or symbol in seen:
            raise ValueError('wrong function identity')
        expected[pos, size] = mask
        seen.add(symbol)
        pos += size
    if seen != set(symbols) or expected != rows:
        raise ValueError('coverage mismatch')
    return gain


# Two short functions trade with one larger one. Fixed occupants of
# both pages prevent an apparent saving if they touch the same phases.
pair = [[(4, 2), (4, 2)], [(8, 4)]]
if exercise(pair, {(8, 4): 4, (4104, 4): 2}) != 2:
    raise ValueError('missed two-for-one exchange')
if exercise(pair, {(8, 4): 6, (4104, 4): 6}):
    raise ValueError('spurious saving')
rng = random.Random(265)
for trial in range(100):
    groups = [[(rng.randrange(1, 16)*4, rng.choice((2, 4, 6, 8, 16, 32, 64)))
               for _ in range(rng.randrange(2, 15))] for _ in range(10)]
    exercise(groups, {(4096*p-4, 8): 2 << (p % 5) for p in range(1, 10)})
print('group identity, coverage, page boundaries and phase checks passed')
