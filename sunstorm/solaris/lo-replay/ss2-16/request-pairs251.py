# SPDX-License-Identifier: MPL-2.0
"""Measure request widths before the UFS accounting splits them into spans.

A paired read is one page-aligned 8 KiB request within an installed file.
A separate 4 KiB request for one half proves only that it was also fetched
alone. Neither observation identifies the faulting address or unused bytes.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
from pathlib import Path
import runpy
import sys

traffic = runpy.run_path(str(Path(__file__).with_name('suite-traffic251.py')))
apps = ('calc', 'writer', 'draw')
page = 4096
prefix = traffic['prefix'] + 'libreoffice/'
fields = ('single', 'pair_neither', 'pair_one', 'pair_both', 'other')


class Window:
    def __init__(self):
        self.singles = set()
        self.pairs = Counter()
        self.cost = Counter()

    def add(self, name, offset, length):
        if offset < 0 or length <= 0 or offset % 512 or length % 512:
            raise ValueError('unaligned file span')
        key = name, offset
        if length == page and offset % page == 0:
            self.singles.add(key)
            self.cost['single'] += length
        elif length == 2*page and offset % page == 0:
            self.pairs[key] += length
        else:
            self.cost['other'] += length

    def summary(self):
        out = self.cost.copy()
        for (name, offset), length in self.pairs.items():
            count = sum((name, pos) in self.singles for pos in (offset, offset+page))
            out[('pair_neither', 'pair_one', 'pair_both')[count]] += length
        return out


def coalesce(ranges, offsets):
    # An 8 KiB request can begin halfway through a UFS block. Require
    # continuity in both file coordinates and disk coordinates.
    out = []
    for start, end, kind in ranges:
        if out and out[-1][1] == start and start in offsets and out[-1][0] in offsets:
            base, _, previous = out[-1]
            name, offset = offsets[base]
            if previous == kind and offsets[start] == (name, offset+start-base):
                out[-1] = base, end, kind
                continue
        out.append((start, end, kind))
    return out


def analyze(vm):
    blockmap = vm/'map.tsv'
    ranges = traffic['extents'](blockmap, False)
    offsets = {}
    for line in blockmap.read_text().splitlines():
        start, size, offset, name = line.split('\t', 3)
        if name.startswith(prefix):
            offsets[int(start)] = (name, int(offset))
    ranges = coalesce(ranges, offsets)
    starts = [a for a, _, _ in ranges]
    windows = defaultdict(Window)
    raw = Counter()
    attributed = Counter()
    request = None

    def begin(tag, start, size):
        nonlocal request
        request = (start, size)
        if not tag.endswith('-start'):
            raw[tag] += size

    def span(tag, kind, start, length):
        if tag.endswith('-start'):
            return
        i = bisect_right(starts, start)-1
        if i < 0:
            return
        base, end, expected = ranges[i]
        if start >= end or base not in offsets:
            return
        if start+length > end or expected != kind:
            raise ValueError('span outside source extent')
        name, offset = offsets[base]
        attributed[name] += length
        app, step = tag.split('-', 1)
        # Use only exact launch markers. End navigation is interaction.
        phase = step if step in ('open', 'reopen') else 'exit' if step.endswith('-exit') else 'action'
        process = 'reopen' if step in ('reopen', 'end', 'reopen-exit') else 'open'
        window = windows[app, process, phase]
        if request != (start, length):
            window.cost['other'] += length
        else:
            window.add(name, offset+start-base, length)

    totals = traffic['report'](vm, ranges, apps, False, emit=False,
                               on_request=begin, on_span=span)
    if sum(raw.values()) != sum(sum(c.values()) for (_, p), c in totals.items() if p != 'between'):
        raise ValueError('raw request accounting')
    out = defaultdict(Counter)
    crossed = Counter()
    for (app, process, phase), window in windows.items():
        out[phase].update(window.summary())
        crossed[phase] += sum(n for (_, pos), n in window.pairs.items() if pos % (2*page))
    for app in apps:
        for phase in ('open', 'reopen'):
            if (app, phase, phase) not in windows:
                raise ValueError('missing launch')
    if sum(sum(row.values()) for row in out.values()) != sum(attributed.values()):
        raise ValueError("lost installation reads")
    return out, crossed, attributed


if __name__ == '__main__':
    print('run phase total_B', *fields, 'of_pairs_cross_block')
    for arg in sys.argv[1:]:
        vm = Path(arg)
        result, crossed, _ = analyze(vm)
        for phase, cost in result.items():
            print(vm.parent.name, phase, sum(cost.values()), *(cost[k] for k in fields), crossed[phase])
