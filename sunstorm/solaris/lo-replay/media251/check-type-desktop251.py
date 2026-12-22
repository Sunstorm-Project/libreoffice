# SPDX-License-Identifier: MPL-2.0
"""Compare SPARC scalar clones in matched stripped and full desktop images."""
from collections import Counter, defaultdict
from pathlib import Path
import runpy
import sys

types = runpy.run_path(str(Path(__file__).with_name('type-desktop251.py')))


def measure(binary, symbols):
    variants = types['duplicates'](binary, symbols)
    counts = Counter()
    sizes = defaultdict(set)
    total = 0
    for (name, length), starts in variants.items():
        counts[name] += len(starts)
        sizes[name].add(length)
        total += length * len(starts)
    if any(count < 2 for count in counts.values()):
        raise ValueError('selected an isolated definition')
    print(binary.name, len(counts), 'names,', sum(counts.values()), 'bodies,',
          total, 'text bytes,', sum(len(v) > 1 for v in sizes.values()), 'mixed lengths')
    return sizes, total


def check(before, original, after, trial):
    # This method has 23 different local sizes on the 413 desktop. Grouping
    # by (name, size) used to miss the entire family.
    prop = '_ZN3com3sun4star5beans22cppu_detail_getUnoTypeEPKNS2_12XPropertySetE.isra.0'
    prior, old_size = measure(before, original)
    current, new_size = measure(after, trial)
    if len(prior.get(prop, ())) < 2:
        raise ValueError('missing the variable-size XPropertySet control')
    if prop in current or new_size >= old_size:
        raise ValueError('repeated desktop definitions remain')
    for binary, symbols in ((before, trial), (after, original)):
        try:
            measure(binary, symbols)
        except ValueError as exc:
            if str(exc) == 'traced .text differs from reference ELF':
                continue
            raise
        raise ValueError('accepted symbols from another build')


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))
