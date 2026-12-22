# SPDX-License-Identifier: MPL-2.0
"""Bracket QEMU CPU for SS2 launch windows. These include harness waits and idle time."""
import argparse
from decimal import Decimal
from pathlib import Path
import runpy
import sys
from statistics import median

here = Path(__file__).resolve().parent
compare = runpy.run_path(str(here/'compare-cost251.py'))
suite, cost = compare['suite'], compare['cost']
second = 1_000_000_000


def host_samples(path, *, context=False, suite_end=None):
    header, *lines = path.read_text().splitlines()
    if header.split()[:4] != ['wall_ns', 'mono_ns', 'cost_ns', 'qemu_cpu_ms']:
        raise ValueError('unexpected host clock columns')
    if context and header.split()[4:] != [
            'qemu_rss_KiB', 'qemu_pageins', 'host_page_B', 'host_pageins',
            'host_pageouts', 'host_swapins', 'host_swapouts', 'host_compressions',
            'host_decompressions']:
        raise ValueError('unexpected host counter columns')
    samples = []
    for i, line in enumerate(lines):
        wall, mono, duration, cpu = map(int, line.split()[:4])
        if duration <= 0 or cpu < 0:
            raise ValueError(line)
        if samples:
            if (wall <= samples[-1][1] or mono <= last_mono
                    or abs(wall-mono-offset) > second//10):
                raise ValueError('host clock discontinuity')
        else:
            offset = wall-mono
        # macOS ps can report a zeroed process at teardown. Accept only
        # a single final observation after a live post-exit observation.
        # It cannot provide either side of a launch CPU bracket.
        if samples and cpu < samples[-1][2]:
            cells = line.split()
            if (suite_end is None or i != len(lines)-1
                    or samples[-1][0] <= suite_end+second//100
                    or header.split()[4:7] != ['qemu_rss_KiB', 'qemu_pageins', 'host_page_B']
                    or len(cells) != 13 or cells[3:6] != ['0', '0', '0']
                    or int(lines[i-1].split()[4]) <= 0):
                raise ValueError('decreasing QEMU CPU')
            prior = list(map(int, lines[i-1].split()[6:]))
            current = list(map(int, cells[6:]))
            if (current[0] <= 0 or current[0] != prior[0] or
                    any(b < a for a, b in zip(prior[1:], current[1:], strict=True))):
                raise ValueError('inconsistent host counters at teardown')
            print('Excluded final zeroed QEMU sample after suite exit:', wall, file=sys.stderr)
            break
        sample = (wall, wall+duration, cpu)
        if context:
            rss, pageins, page_size, *counts = map(int, line.split()[4:])
            if len(counts) != 6 or page_size <= 0 or min(rss, pageins, *counts) < 0:
                raise ValueError('invalid host counters')
            sample += (pageins, page_size, counts[3])
            if samples and (page_size != samples[-1][4] or pageins < samples[-1][3]
                            or counts[3] < samples[-1][5]):
                raise ValueError('host counter reset or page size change')
        samples.append(sample)
        last_mono = mono
    return samples


def bracket(samples, stamp):
    # Timestamps are recorded to hundredths. Exclude any sample overlapping
    # that precision interval. ps ran somewhere inside the sampling cost.
    margin = second//100
    left = next((s for s in reversed(samples) if s[1] < stamp-margin), None)
    right = next((s for s in samples if s[0] > stamp+margin), None)
    if not left or not right or right[1]-left[0] > 10*second:
        raise ValueError('incomplete host coverage')
    return left[2], right[2]


def host_context(samples, start, end):
    # Use only complete observations, including for cumulative counter deltas.
    # The Mac swap counters include unrelated processes. Never use these
    # durations as a scaling factor for the guest CPU measurements.
    margin = second//100
    inside = [s for s in samples if start+margin < s[0] and s[1] < end-margin]
    if len(inside) < 2 or any(b[0]-a[0] > 10*second for a, b in zip(inside, inside[1:])):
        raise ValueError('incomplete host sampling inside launch')
    first, last = inside[0], inside[-1]
    costs = [s[1]-s[0] for s in inside]
    return (len(inside), (last[0]-first[0])//1_000_000,
            f'{median(costs)/1e6:.3f}', f'{max(costs)/1e6:.3f}',
            last[3]-first[3], (last[5]-first[5])*first[4])


def windows(vm, blockmap=None):
    counters = suite['counters'](vm, curve_ram=16)
    phases = compare['measure'](vm, blockmap) if blockmap is not None else None
    times = {}
    previous = 0
    for line in (vm/'symbol-io.tsv').read_text().splitlines():
        key, value, *_ = line.split()
        stamp = int(Decimal(value)*second)
        if stamp < previous:
            raise ValueError('decreasing checkpoint time')
        times[key] = previous = stamp
    if not key.endswith('-reopen-exit'):
        raise ValueError('missing final exit marker')
    samples = host_samples(vm/'host-vm.tsv', context=blockmap is not None, suite_end=previous)
    guest = {}

    def add(tag, first, last, rss, brk, cpu, minor, major, read, written):
        guest[tag] = cpu, read, written

    for app in suite['apps']:
        for mode in ('open', 'reopen'):
            tag = app+'-'+mode
            start = tag+'-start'
            cost['report'](vm, app, mode, marked=True, emit=add)
            cpu, read, written = guest[tag]
            if (times[tag] <= times[start] or cpu < 0 or
                    (read, written) != tuple(b-a for a, b in
                                             zip(counters[start][:2], counters[tag][:2]))):
                raise ValueError('inconsistent launch '+tag)
            left, first = bracket(samples, times[start])
            last, right = bracket(samples, times[tag])
            row = (tag, (times[tag]-times[start])//1_000_000,
                   cpu, max(0, last-first), right-left)
            if phases is not None:
                files, writes, proc, major, rss, brk = phases[tag]
                if (sum(files.values()), writes, proc) != (read, written, cpu):
                    raise ValueError('inconsistent launch metrics '+tag)
                row += (read, files['[swap]'], major, rss, brk)
                row += host_context(samples, times[start], times[tag])
            yield row


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vm', type=Path)
    parser.add_argument('--host-context', type=Path, metavar='UFS_MAP',
                        help='include guest paging and complete host samples per launch')
    args = parser.parse_args()
    rows = list(windows(args.vm, args.host_context))
    header = 'launch wall_ms solaris_app_cpu_ms qemu_cpu_inner_ms qemu_cpu_outer_ms'
    if args.host_context is not None:
        header += (' guest_read_B guest_swap_read_B app_major app_rss_KiB app_brk_KiB'
                   ' samples sample_span_ms poll_median_ms poll_max_ms'
                   ' qemu_pageins host_swapout_B')
    print(header)
    for row in rows:
        print(*row)
