# SPDX-License-Identifier: MPL-2.0
"""Check launch interval histograms and file attribution by direct enumeration."""
from collections import Counter
from itertools import product
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

ops = runpy.run_path(str(Path(__file__).with_name('launch-distance251.py')))
sector = ops['sector']


def fixtures():
    keys = [('one', 0), ('one', sector), ('two', 0)]
    for length in range(9):
        for stream in product(keys, repeat=length):
            hist, files, last = Counter(), Counter(), {}
            expected, actual = {}, {}
            for i, key in enumerate(stream):
                if key in last:
                    between = set(stream[last[key]+1:i])
                    hist[len(between)*sector] += sector
                    for name, pos in between:
                        expected.setdefault(name, Counter())[pos, sector] += sector
                        files[name] += sector
                last[key] = i
            if ops['distances'](stream, actual) != (hist, files) or actual != expected:
                raise ValueError(stream)


def padding():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root/'small').write_bytes(bytes(380))
        offsets = {ops['prefix']+'small': {(0, sector): sector*2, (sector, sector): sector}}
        if ops['sections'](root, offsets) != {'[non-ELF]': 760, '[outside]': 3*sector-760}:
            raise ValueError('allocation padding counted as file contents')
        for key, pos in (('../small', 0), ('small', 8192)):
            try:
                ops['sections'](root, {ops['prefix']+key: {(pos, sector): sector}})
            except ValueError:
                continue
            raise ValueError('invalid section input accepted')


def verify(blockmap, vm):
    shared = ops['shared']
    expected = shared['reuse']['measure'](blockmap, vm, launch_only=True)
    streams = ops['collect'](blockmap, vm)
    for tag, stream in streams.items():
        app, phase = tag.split('-')
        actual = Counter(stream)
        counts = {(name, offset): size//sector for name, rows in expected.items()
                  if name.startswith(ops['prefix']) for (a, p, offset), size in rows.items()
                  if (a, p) == (app, phase)}
        if counts != actual:
            raise ValueError(('sector mismatch', tag))
    print('All six launch sector counts matched', vm.name)


if __name__ == '__main__':
    fixtures()
    padding()
    print('9841 sequences matched direct enumeration')
    if len(sys.argv) > 1:
        verify(*map(Path, sys.argv[1:]))
