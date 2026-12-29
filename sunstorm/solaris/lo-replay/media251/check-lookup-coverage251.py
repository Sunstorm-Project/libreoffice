# SPDX-License-Identifier: MPL-2.0
"""Exhaustively compare byte subsets with the parallel name-coverage classifier."""
from pathlib import Path
import runpy

classify = runpy.run_path(str(Path(__file__).with_name('lookup-coverage251.py')))['classify']
for size in range(1, 13):
    # Each bit stands for a separate interval. Exercise every combination
    # of holes, suffixes, adjacent words, short strings and terminators.
    spans = []
    expected = [0, 0, 0]
    for pattern in range(1, 1 << size):
        bit = 1 << pattern
        positions = [i for i in range(size) if pattern & (1 << i)]
        if len(positions) == size:
            category = 0
        elif len(positions) >= 4 and positions == list(range(len(positions))):
            category = 1
        else:
            category = 2
        expected[category] |= bit
        spans.extend((i, i, bit) for i in positions)
    if classify(size, spans) != tuple(expected):
        raise AssertionError(size)
if classify(9, [(0,3,7), (4,7,3), (8,8,1), (7,8,4)]) != (1,2,4):
    raise AssertionError('overlapping words')
for bad in [(-1,0,1), (0,9,1), (3,2,1), (0,1,0)]:
    try:
        classify(9, [bad])
    except ValueError:
        continue
    raise AssertionError(bad)
print('Exhaustive name coverage, overlapping reads and invalid ranges passed')
