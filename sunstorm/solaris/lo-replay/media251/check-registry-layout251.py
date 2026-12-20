"""Compare directory pages visited by successful UNOIDL binary searches."""
from pathlib import Path
import runpy
import sys

layout = runpy.run_path(str(Path(__file__).with_name('registry-layout251.py')))
require = layout['require']


def footprint(data):
    tables = layout['directories'](data)
    paths = {}
    for parent, (offset, entries) in tables.items():
        for name, _, target in entries:
            pages = set(paths[parent]) if parent else set()
            lo, hi = 0, len(entries)
            while lo < hi:
                mid = (lo + hi) // 2
                key, start, pos = entries[mid]
                # Include whole names and entries, excluding entity bodies.
                for at, size in ((offset+8*mid, 8), (start, len(key)+1)):
                    pages.update(range(at//4096, (at+size-1)//4096+1))
                if key == name:
                    require(pos == target, 'wrong binary search result')
                    if not data[pos]:
                        pages.update(range(pos//4096, (pos+4)//4096+1))
                    paths[parent+(name,)] = pages
                    break
                if key < name:
                    lo = mid + 1
                else:
                    hi = mid
            else:
                raise ValueError('missing entry')
    return paths


for name in ('types.rdb', 'types/offapi.rdb'):
    before, after = [(Path(folder)/name).read_bytes() for folder in sys.argv[1:]]
    require(layout['pack'](before) == after, 'different staged registry')
    old, new = map(footprint, (before, after))
    require(old.keys() == new.keys(), name)
    require(max(map(len, new.values())) <= max(map(len, old.values())), name)
    require(len(set().union(*new.values())) < len(set().union(*old.values())), name)
    for lookups in (old, new):
        print(name, len(lookups), 'entries, directory pages',
              len(set().union(*lookups.values())), 'sum across paths',
              sum(map(len, lookups.values())), 'maximum', max(map(len, lookups.values())))
    require(sum(map(len, new.values())) < sum(map(len, old.values())), name)
    for invalid in (before[:15], before[:8]+bytes(4)+before[12:],
                    before[:12]+b'\xff'*4+before[16:]):
        try:
            layout['pack'](invalid)
        except ValueError:
            continue
        raise ValueError('accepted malformed directory')
