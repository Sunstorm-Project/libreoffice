# SPDX-License-Identifier: MPL-2.0
"""Bracket QEMU CPU for SS2 launch windows. These include harness waits and idle time."""
from decimal import Decimal
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
compare = runpy.run_path(str(here/'compare-cost251.py'))
suite, cost = compare['suite'], compare['cost']
second = 1_000_000_000


def host_samples(path):
    header, *lines = path.read_text().splitlines()
    if header.split()[:4] != ['wall_ns', 'mono_ns', 'cost_ns', 'qemu_cpu_ms']:
        raise ValueError('unexpected host clock columns')
    samples = []
    for line in lines:
        wall, mono, duration, cpu = map(int, line.split()[:4])
        if duration <= 0 or cpu < 0:
            raise ValueError(line)
        if samples:
            if (wall <= samples[-1][1] or mono <= last_mono or cpu < samples[-1][2]
                    or abs(wall-mono-offset) > second//10):
                raise ValueError('host clock discontinuity or decreasing CPU')
        else:
            offset = wall-mono
        samples.append((wall, wall+duration, cpu))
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


def windows(vm):
    counters = suite['counters'](vm, curve_ram=16)
    samples = host_samples(vm/'host-vm.tsv')
    times = {}
    previous = 0
    for line in (vm/'symbol-io.tsv').read_text().splitlines():
        key, value, *_ = line.split()
        stamp = int(Decimal(value)*second)
        if stamp < previous:
            raise ValueError('decreasing checkpoint time')
        times[key] = previous = stamp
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
            yield (tag, (times[tag]-times[start])//1_000_000,
                   cpu, max(0, last-first), right-left)


if __name__ == '__main__':
    rows = list(windows(Path(sys.argv[1])))
    print('launch wall_ms solaris_app_cpu_ms qemu_cpu_inner_ms qemu_cpu_outer_ms')
    for row in rows:
        print(*row)
