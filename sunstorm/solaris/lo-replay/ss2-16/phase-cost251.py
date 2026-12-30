"""Analyze serial checkpoints or estimate phase costs from older quiet periods.

Device counters are whole-guest deltas at driver checkpoints. Process
boundaries use received sample counts in marked mode, otherwise quiet periods. Neither
the watch clock nor the host's sampling intervals measure UI latency.
"""
import argparse
from bisect import bisect_right
import re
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

def marked_points(base, tags, count):
    # The host records serial byte counts at each QEMU I/O checkpoint.
    # Accept only complete lines already received at that point.
    log = base.with_suffix('.log').read_bytes()
    markers = list(re.finditer(rb'(?m)^watch251 ([0-9]+)\r*\n', log))
    if [int(m[1]) for m in markers] != list(range(1, count+1)):
        raise ValueError(f'{base} incomplete or out-of-order watch stream')
    ends = [m.end() for m in markers]
    points = []
    previous = 0
    lines = base.with_suffix('.offsets').read_text().splitlines()
    for expected,line in zip(tags,lines,strict=True):
        tag,offset = line.split()
        offset = int(offset)
        if tag != expected or not previous < offset <= len(log):
            raise ValueError(f'{base} invalid checkpoint {line}')
        previous = offset
        i = bisect_right(ends,offset)-1
        if i < 0 or (points and i <= points[-1][0]):
            raise ValueError(f'{base} no new sample at {tag}')
        points.append((i,i))
    if points[-1][0] == count-1:
        raise ValueError(f'{base} exit has no independent sample')
    return points


def report(vm, app, mode, marked=False, folder=None, *, emit=print, exit_samples=None, corrections=False):
    if folder is None:
        folder = vm / ('results' if app == 'calc' else 'warm-' + app)
    rows = counts((folder / f'{app}-{mode}.txt').read_text())
    names = [mode]
    if mode == 'open':
        names.extend(edits[app])
        if corrections:
            names.extend(['correction-first','correction-repeat'])
        names.extend(['home', 'down', 'back', 'save'])
    elif mode == 'reopen' and app == 'writer':
        names.append('end')
    tags = [app + '-' + name for name in [mode+'-start', *names, mode+'-exit']]
    records = [(key, list(group)[-1][1]) for key, group in
               groupby(read_samples(folder / (app+'-io.tsv')), key=lambda r: r[0])]
    index = [k for k, _ in records].index(tags[0])
    checkpoints = records[index:index+len(tags)]
    if [k for k, _ in checkpoints] != tags:
        raise ValueError('unexpected checkpoint sequence ' + tags[0])
    if marked:
        points = marked_points(folder/f'{app}-{mode}', tags[1:-1], len(rows))
    else:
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
        if marked:
            sample = rows[start:settled+1]
            if exit_samples is not None and tag == tags[-1]:
                # Host disk checkpoints bracket shutdown. /proc counters
                # stop at the last successful poll before the PID vanishes.
                # Keep clocks separate and expose how far teardown got.
                exit_samples(tag, len(sample), disk[0]-before[0], end[0]-prev[0],
                             end[2]-prev[2], end[-1]-rows[stop-1][-1])
            emit(tag, start+1, settled+1, peak, max(r[3] for r in sample),
                  cpu, end[-2]-prev[-2], end[-1]-prev[-1],
                  disk[1]-before[1],disk[2]-before[2])
            prev, start = end, settled+1
            continue
        print(tag, end[0]-rows[0][0], peak, cpu, idle_cpu, end[-1]-prev[-1],
              disk[1]-before[1], disk[2]-before[2])
        prev, start = idle, settled+1

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('vm', type=Path)
    p.add_argument('--apps', nargs='+', choices=tuple(edits), default=list(edits))
    p.add_argument('--modes', nargs='+', choices=('open','reopen','new'), default=['open','reopen'])
    p.add_argument('--marked', action='store_true')
    p.add_argument('--folder',type=Path)
    p.add_argument('--curve-ram', type=int, choices=(16,32,48,64), default=16)
    p.add_argument('--corrections', action='store_true')
    args = p.parse_args()
    if 'new' in args.modes and (args.modes != ['new'] or args.curve_ram != 64
                                or not args.marked or args.corrections):
        p.error('new requires a separate marked 64 MiB run')
    if args.corrections and (args.apps != ['writer'] or not args.marked):
        p.error('--corrections requires a separate marked Writer run')
    if args.folder and len(args.apps)!=1:
        p.error('--folder requires one application')
    settings = (args.vm/'test-mode.txt').read_text().splitlines()
    if f'ram_MiB={args.curve_ram}' not in settings or 'disk_bytes_per_second=4194304' not in settings:
        p.error(f'expected {args.curve_ram} MiB and 4 MiB/s')
    if args.marked:
        print('phase first_sample last_sample peak_rss_KiB peak_brk_KiB cpu_ms minor major guest_read_B guest_write_B')
    else:
        print('phase estimated_end_guest_s peak_rss_KiB active_cpu_ms quiet_cpu_ms major guest_read_B guest_write_B')
    for app in args.apps:
        for mode in args.modes:
            report(args.vm, app, mode, args.marked, args.folder, corrections=args.corrections)
