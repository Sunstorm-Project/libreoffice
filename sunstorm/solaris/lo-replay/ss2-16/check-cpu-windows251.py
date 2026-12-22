# SPDX-License-Identifier: MPL-2.0
"""Validate SS2 launch boundaries and counter handling against an archived run."""
from pathlib import Path
import runpy
import sys
import tempfile

w = runpy.run_path(str(Path(__file__).with_name('cpu-windows251.py')))
second = w['second']
vm, blockmap = map(Path, sys.argv[1:])


def reject(function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except ValueError:
        return
    raise ValueError('accepted invalid sample data')


# Samples touching the marker precision boundary must stay outside.
begin, end = 10*second, 30*second
samples = [(begin+second//100, 11*second, 100, 20, 4096, 100),
           (12*second, 12*second+3_000_000, 900, 22, 4096, 101),
           (16*second, 16*second+6_000_000, 1700, 29, 4096, 104),
           (29*second, end-second//100, 4500, 34, 4096, 110)]
context = w['host_context']
if context(samples, begin, end) != (2, 4000, '4.500', '6.000', 7, 12288):
    raise ValueError('sample boundary or unit error')
reject(context, samples[:2], begin, end)
reject(context, samples, begin, end+second)
reject(w['bracket'], samples, end)
reject(w['bracket'], samples, 20*second)

header, first, following, *_ = (vm/'host-vm.tsv').read_text().splitlines()
with tempfile.TemporaryDirectory() as folder:
    log = Path(folder)/'host-vm.tsv'
    for column, value in [(0, first.split()[0]), (1, first.split()[1]), (2, '0'),
                          (3, int(first.split()[3])-1), (5, '0'), (6, '8191'),
                          (10, int(first.split()[10])-1)]:
        a, b = first.split(), following.split()
        if column == 5:
            a[5] = '1'
        b[column] = str(value)
        log.write_text('\n'.join([header, ' '.join(a), ' '.join(b)]))
        reject(w['host_samples'], log, context=True)

plain = list(w['windows'](vm))
detail = list(w['windows'](vm, blockmap))
if len(plain) != 6 or plain != [row[:5] for row in detail]:
    raise ValueError('legacy launch report changed')
for tag, wall, cpu, inner, outer, read, swap, major, rss, brk, n, span, med, peak, ins, out in detail:
    if not (0 < span < wall and inner <= outer and 0 <= swap <= read and
            n >= 2 and 0 <= float(med) <= float(peak)):
        raise ValueError(tag)
print('Six launch windows matched. Boundary, gap and counter checks passed.')
