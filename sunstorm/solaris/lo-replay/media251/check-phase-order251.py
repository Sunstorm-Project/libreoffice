"""Check phase placement against the matching unstripped SPARC core."""
from collections import Counter
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
lib = runpy.run_path(str(here/'block-order251.py'))


def inspect(elf, masks):
    functions = list(lib['functions'](elf))
    counts = Counter(n for n, _, _ in functions)
    return (Counter((n, length) for n, _, length in functions),
            {n: (pos, length) for n, pos, length in functions if n in masks and counts[n] == 1})


def compare(before, after, table, active=0xfffffffe):
    masks = {n: int(bits) for n, bits in (line.split() for line in table.read_text().splitlines())}
    if not active or active & ~0xfffffffe or any(mask & ~active for mask in masks.values()):
        raise ValueError('phase outside application profile')
    a, old = inspect(before, masks)
    b, new = inspect(after, masks)
    if a != b or not old or old.keys() != new.keys():
        raise ValueError(('changed functions', (a-b).most_common(3), (b-a).most_common(3)))
    total = [0]*4
    for bit in range(1, 32):
        if not active & (1 << bit):
            continue
        names = [n for n in old if masks[n] & (1 << bit)]
        row = []
        for full in (False, True):
            for image in (old, new):
                pages = set()
                for n in names:
                    start, size = image[n]
                    end = start + (size if full else 1)
                    pages.update(range(start//4096, (end-1)//4096+1))
                row.append(len(pages))
        print(bit, len(names), *row)
        if not names or row[1] > row[0] or row[3] > row[2]:
            raise ValueError(('phase page regression', bit))
        total = [x+y for x,y in zip(total,row)]
    print(len(old), 'unique names, entry and full spans', *total)
    if total[1] >= total[0] or total[3] >= total[2]:
        raise ValueError('no overall reduction')


if __name__ == '__main__':
    compare(*map(Path, sys.argv[1:]))
