# SPDX-License-Identifier: MPL-2.0
"""Check request accounting against independent pre-existing file reports."""
from collections import Counter
from pathlib import Path
import csv
import hashlib
import runpy
import sys

pairs = runpy.run_path(str(Path(__file__).with_name('request-pairs251.py')))
merge = pairs['coalesce']
page = pairs['page']
blocks = [(i*page, (i+1)*page, 'core') for i in range(6)]
files = {i*page: ('a', i*page) for i in range(6)}
assert merge(blocks, files) == [(0, 6*page, 'core')]
files[2*page] = ('b', 2*page)
files[4*page] = ('a', 0)
assert merge(blocks, files) == [(0, 2*page, 'core'), *blocks[2:]]
assert merge([blocks[0], blocks[4]], {0: ('a', 0), 4*page: ('a', page)}) == [blocks[0], blocks[4]]
w = pairs['Window']()
w.add('a', 0, 2*page)
w.add('a', page, 2*page)
w.add('a', page, 2*page)
w.add('b', page, 2*page)
w.add('a', 512, page)
w.add('a', 0, 3*page)
assert w.summary()['pair_neither'] == 8*page
w.add('a', page, page)
w.add('a', 2*page, page)
assert w.summary() == Counter(single=2*page, pair_neither=2*page, pair_one=2*page,
                             pair_both=4*page, other=4*page)
for offset, length in [(-512, page), (1, page), (0, 0), (0, 511)]:
    try:
        w.add('a', offset, length)
    except ValueError:
        continue
    raise AssertionError('invalid range accepted')

for arg in sys.argv[1:]:
    run = Path(arg)
    vm = run/'capture'
    if set((vm/'test-mode.txt').read_text().splitlines()) != {
            'ram_MiB=16', 'role=qualification', 'disk_bytes_per_second=4194304'}:
        raise ValueError('different guest mode')
    digest = hashlib.sha256((vm/'map.tsv').read_bytes()).hexdigest()
    proof, = vm.glob('provenance*.txt')
    if not any(line.startswith(digest+'  ') and line.endswith('/map.tsv')
               for line in proof.read_text().splitlines()):
        raise ValueError('unmatched UFS map')
    result, crossed, measured = pairs['analyze'](vm)
    with (run/'reports/files.tsv').open() as f:
        expected = {r['path']: int(r['total_B'])-int(r['between'])
                    for r in csv.DictReader(f, delimiter='\t') if r['path'].startswith(pairs['prefix'])}
    if measured != Counter(expected):
        raise ValueError('per-file mismatch')
    launch = result['open'] + result['reopen']
    total = sum(launch.values())
    paired = sum(n for key,n in launch.items() if key.startswith('pair_'))
    shifted = crossed['open'] + crossed['reopen']
    if not 0 < shifted <= paired <= total:
        raise ValueError('pair totals')
    print(run.name, len(measured), 'files, launch MiB total/single/pair/other/shifted',
          *(round(v/1048576, 3) for v in [total, launch['single'], paired, launch['other'], shifted]))
