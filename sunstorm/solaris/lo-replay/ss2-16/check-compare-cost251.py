"""Cross-check operation attribution against the archived suite and process reports."""
import csv
from pathlib import Path
import runpy
import sys

m = runpy.run_path(str(Path(__file__).with_name('compare-cost251.py')))
vm, blockmap, phases, files = map(Path,sys.argv[1:])
rows = m['measure'](vm, blockmap)
with phases.open() as stream:
    phase_rows = list(csv.DictReader(stream, delimiter=' '))
seen = set()
for r in phase_rows:
    key = r['phase']
    reads, written, cpu, major, rss, brk = rows[key]
    actual = (sum(reads.values()), written, cpu, major, rss, brk)
    expected = tuple(int(r[k]) for k in ('guest_read_B','guest_write_B','cpu_ms','major',
                                          'peak_rss_KiB','peak_brk_KiB'))
    if key in seen or actual != expected:
        raise ValueError((key, actual, expected))
    seen.add(key)
if seen != {k for k in rows if not k.endswith('-reopen-start')}:
    raise ValueError('incomplete phases')

with files.open() as stream:
    by_file = list(csv.DictReader(stream, delimiter='\t'))
groups = m['breakdown'](rows)
# The archived UFS report includes the post-reopen End key in reopen.
# Count that navigation separately from application startup here.
for r in by_file:
    path = r['path']
    end = rows['writer-end'][0][path]
    expected = {
        'startup': int(r['open']) + int(r['reopen']) - end,
        'interaction': int(r['edit']) + int(r['scroll']) + end,
        'save': int(r['save']),
        'shutdown': int(r['exit']),
        'between': int(r['between']),
        'active': int(r['total_B']) - int(r['exit']) - int(r['between']),
    }
    if {k: v[0][path] for k, v in groups.items()} != expected:
        raise ValueError((path, 'grouped file attribution mismatch'))
for app in m['apps']:
    total = m['combine']([v for k,v in rows.items() if k.startswith(app+'-')])
    expected = {r['path']:int(r[app]) for r in by_file if int(r[app])}
    if any(r['run']!=vm.name for r in by_file) or dict(total[0]) != expected:
        raise ValueError((app,'file attribution mismatch'))
    if any(m['delta'](total,total).values()):
        raise ValueError('nonzero self comparison')
print(vm.name, len(seen), 'phases and', len(by_file), 'file records matched')
