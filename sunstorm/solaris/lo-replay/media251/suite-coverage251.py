"""Rank remaining shared-core units by traced function spread in the SS2 suite."""
import argparse
from bisect import bisect_left
from collections import Counter
from pathlib import Path
import re
import runpy

order = runpy.run_path(str(Path(__file__).with_name('block-order251.py')))
prefix = '/tmp/check/workdir/CxxObject/'
unit = re.compile(r'^ +\.text +0x([0-9a-f]+) +0x([0-9a-f]+) +('+prefix+r'[\w./+-]+\.o)$')


def inputs(path):
    active = False
    with path.open(errors='replace') as stream:
        for row in stream:
            if row.startswith('.text '):
                active = True
            elif active and row.startswith('.'):
                break
            elif active and (match := unit.match(row)):
                start, length, obj = match.groups()
                if int(length, 16):
                    yield int(start, 16), int(length, 16), obj


def rank(reference, trace, current):
    # Only consider unsplit upstream .text present in both maps. This leaves
    # local overlays, generated input and previously split objects untouched.
    scores = order['weights'](reference/'libsofficeapp.so', trace)
    sizes = {name: size for name, _, size in order['functions'](reference/'libsofficeapp.so')
             if name in scores}
    hits = sorted((pos, mask, sizes[name]) for name, (mask, pos) in scores.items())
    entries = [t[0] for t in hits]
    eligible = {obj for _, _, obj in inputs(current/'layout.map')}
    ranks = Counter()
    for base, length, obj in inputs(reference/'layout.map'):
        if obj not in eligible:
            continue
        source = obj[len(prefix):-2]
        if not Path('/src', source+'.cxx').is_file():
            continue
        pages = set()
        weight = total = 0
        for pos, mask, size in hits[bisect_left(entries, base):bisect_left(entries, base+length)]:
            if pos+size > base+length:
                raise ValueError((obj, pos, size))
            total += size
            weight += mask.bit_count()
            pages.update(range(pos//4096, (pos+size+4095)//4096))
        if pages:
            # Count phase coverage plus space occupied by unrelated text on
            # the same pages. This is a priority score, never a RAM estimate.
            ranks[source] += weight*4096 + max(0, len(pages)*4096-total)
    if not ranks:
        raise ValueError('no eligible traced units')
    return ranks


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for key in ('reference', 'trace', 'current'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    for name, score in rank(args.reference, args.trace, args.current).most_common():
        print(name, score)
