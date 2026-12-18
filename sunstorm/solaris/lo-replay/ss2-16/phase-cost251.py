"""Estimate guest process phase costs from quiet periods in a paired SS2 run.

Device counters are whole-guest deltas at driver checkpoints. Process
boundaries are inferred independently from ordered quiet periods. Neither
the watch clock nor the host's sampling intervals measure UI latency.
"""
import argparse
from itertools import groupby
from pathlib import Path
import runpy

read_samples = runpy.run_path(str(Path(__file__).with_name('paired-io251.py')))['read_samples']
edits = {'calc': ['first', 'formula'], 'writer': ['edit', 'break', 'second'],
         'draw': ['select']}

def quiet(rows, seconds):
    for _, group in groupby(enumerate(rows), key=lambda item: item[1][-1]):
        chunk = list(group)
        i, a = chunk[0]
        _, b = chunk[-1]
        duration = b[0] - a[0]
        if (duration >= seconds and len(chunk) >= seconds // 2 and
                sum(b[4:6]) - sum(a[4:6]) < 20 * duration):
            yield i, chunk[-1][0]

def counts(rows):
    header, *lines = rows.splitlines()
    if header.split() != 'epoch rssKiB virtKiB brkKiB userMs sysMs minor major'.split():
        raise ValueError(header)
    values = [list(map(int, line.split())) for line in lines]
    if not values or any(len(row) != 8 or min(row) < 0 for row in values):
        raise ValueError('bad watch samples')
    for a, b in zip(values, values[1:]):
        if any(a[i] > b[i] for i in (0, 4, 5, 6, 7)):
            raise ValueError('non-monotonic watch samples')
    return values

def report(vm, app, mode):
    folder = vm / ('results' if app == 'calc' else 'warm-' + app)
    rows = counts((folder / f'{app}-{mode}.txt').read_text())
    names = [mode]
    if mode == 'open':
        names.extend(edits[app] + ['home', 'down', 'back', 'save'])
    elif app == 'writer':
        names.append('end')
    tags = [app + '-' + name for name in [mode+'-start', *names, mode+'-exit']]
    records = [(key, list(group)[-1][1]) for key, group in
               groupby(read_samples(folder / (app+'-io.tsv')), key=lambda r: r[0])]
    index = [k for k, _ in records].index(tags[0])
    checkpoints = records[index:index+len(tags)]
    if [k for k, _ in checkpoints] != tags:
        raise ValueError('unexpected checkpoint sequence ' + tags[0])
    points = list(quiet(rows, 15))
    # Fail closed if the boundaries depend on tuning the quiet interval.
    if len(points) != len(names) or points != list(quiet(rows, 18)):
        raise ValueError(f'{tags[0]} ambiguous process boundaries {points}, expected {len(names)}')
    prev = [0]*8
    start = 0
    for j, (stop, settled) in enumerate(points + [(len(rows)-1, len(rows)-1)], 1):
        tag, disk = checkpoints[j]
        before = checkpoints[j-1][1]
        end = rows[stop]
        cpu = sum(end[4:6]) - sum(prev[4:6])
        idle = rows[settled]
        idle_cpu = sum(idle[4:6]) - sum(end[4:6])
        peak = max(row[1] for row in rows[start:settled+1])
        print(tag, end[0]-rows[0][0], peak, cpu, idle_cpu, end[-1]-prev[-1],
              disk[1]-before[1], disk[2]-before[2])
        prev, start = idle, settled+1

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('vm', type=Path)
    p.add_argument('--apps', nargs='+', choices=tuple(edits), default=list(edits))
    p.add_argument('--modes', nargs='+', choices=('open','reopen'), default=['open','reopen'])
    args = p.parse_args()
    settings = (args.vm/'test-mode.txt').read_text().splitlines()
    if 'ram_MiB=16' not in settings or 'disk_bytes_per_second=4194304' not in settings:
        p.error('expected 16 MiB and 4 MiB/s')
    print('phase estimated_end_guest_s peak_rss_KiB active_cpu_ms quiet_cpu_ms major guest_read_B guest_write_B')
    for app in args.apps:
        for mode in args.modes:
            report(args.vm, app, mode)
