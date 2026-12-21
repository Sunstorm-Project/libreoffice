# SPDX-License-Identifier: MPL-2.0
"""Classify QEMU read requests by prior sector reads in the same launch.

Includes guest read-ahead. There is no record of the triggering fault, of
which bytes were used, or of which pages were resident between requests.
"""
from collections import Counter
from itertools import groupby
from pathlib import Path
import runpy
import sys

shared = runpy.run_path(str(Path(__file__).with_name('shared-reads251.py')))
reuse = shared['reuse']
traffic = reuse['traffic']
sector = shared['sector']
prefix = shared['prefix']
mib = shared['mib']


def mapping(blockmap):
    traffic['extents'](blockmap, False)
    result = {}
    for line in blockmap.read_text().splitlines():
        a, n, offset, name = line.split('\t', 3)
        if not name.startswith(prefix):
            continue
        a, n, offset = map(int, (a, n, offset))
        if min(a, offset) < 0 or a % sector or n % sector or offset % sector:
            raise ValueError(('bad installation extent', line))
        for delta in range(0, n, sector):
            result[a+delta] = (name, offset+delta)
    if len(set(result.values())) != len(result):
        raise ValueError('aliased installation extents')
    return result


def checkpoints(samples):
    edits = runpy.run_path(str(Path(__file__).with_name('phase-cost251.py')))['edits']
    expected = []
    for app in reuse['apps']:
        tags = ['open-start', 'open', *edits[app], 'home', 'down', 'back', 'save',
                'open-exit', 'reopen-start', 'reopen']
        if app == 'writer':
            tags.append('end')
        expected.extend(app+'-'+k for k in (*tags, 'reopen-exit'))
    markers = {}
    for label, group in groupby(samples, key=lambda item: item[0]):
        if label in markers:
            raise ValueError(('noncontiguous checkpoint', label))
        for _, sample in group:
            markers[label] = sample
    if list(markers) != expected:
        raise ValueError(('incomplete or reordered suite', list(markers)))
    return markers


def record(blocks, start, size, pos, last, widths, gaps):
    if start < 0 or size <= 0 or size % sector or start % sector:
        raise ValueError(('unaligned request', start, size))
    keys = [blocks[i] for i in range(start, start+size, sector) if i in blocks]
    if not keys:
        return
    if len(set(keys)) != len(keys):
        raise ValueError('aliased installation sector')
    previous = [last[k] for k in keys if k in last]
    for end in previous:
        if pos < end:
            raise ValueError('trace moved backwards')
        # All guest bytes read strictly between successive reads of a
        # particular sector. A read of that sector resets its own distance.
        gap = pos-end
        label = next((m for m in (1, 4, 8, 16, 32, 64) if gap < m*mib), 0)
        gaps[label] += sector
    for key in keys:
        last[key] = pos+size
    if len(keys)*sector != size:
        group = 'partial'
    elif not previous:
        group = 'first'
    elif len(previous) == len(keys):
        group = 'repeat'
    else:
        group = 'mixed'
    widths[size, group, 'requests'] += 1
    widths[size, group, 'bytes'] += len(keys)*sector
    widths[size, group, 'repeat'] += len(previous)*sector


def measure(blockmap, vm):
    blocks = mapping(blockmap)
    markers = checkpoints(traffic['read_samples'](vm/'symbol-io.tsv'))
    by_launch = {}
    pos = count = 0
    previous = None
    with (vm/'reads.trace').open() as stream:
        if traffic['read'](stream) != (0, sector):
            raise ValueError('missing label probe')
        for tag, (_, total, _, ops, _) in markers.items():
            pair = tuple(tag.split('-', 1))
            active = pair in shared['launches']
            if active:
                if previous != tag+'-start' or ops <= count:
                    raise ValueError(('bad launch boundary', previous, tag))
                last, widths, gaps = {}, Counter(), Counter()
            while count < ops:
                start, size = traffic['read'](stream)
                if active:
                    record(blocks, start, size, pos, last, widths, gaps)
                pos += size
                count += 1
            if total != pos or ops != count:
                raise ValueError(('trace counters', tag, total, pos, ops, count))
            if active:
                by_launch[pair] = widths, gaps
            previous = tag
            if tag == shared['launches'][-1][0]+'-reopen-exit':
                break
    if tuple(by_launch) != shared['launches']:
        raise ValueError(('incomplete or reordered launches', tuple(by_launch)))
    return by_launch


def report(blockmap, vm):
    launches = measure(blockmap, vm)
    files = reuse['measure'](blockmap, vm, launch_only=True)
    widths, gaps = Counter(), Counter()
    print('launch read_B repeat_B full_repeat_requests_B')
    for pair, (w, g) in launches.items():
        sizes = [n for name, rows in files.items() if name.startswith(prefix)
                 for (app, phase, _), n in rows.items() if (app, phase) == pair]
        total = sum(sizes)
        repeated = total - len(sizes)*sector
        generated = sum(v for (_, _, k), v in w.items() if k == 'bytes')
        overlap = sum(v for (_, _, k), v in w.items() if k == 'repeat')
        if not sizes or generated != total or overlap != repeated or sum(g.values()) != repeated:
            raise ValueError(('sector mismatch', pair, generated, total, overlap, repeated))
        print('-'.join(pair), total, repeated,
              sum(v for (_, group, k), v in w.items() if k == 'bytes' and group == 'repeat'))
        widths.update(w)
        gaps.update(g)
    print('request_B class requests installation_B repeated_B')
    for size, group in sorted({(s, g) for s, g, _ in widths}):
        print(size, group, *(widths[size, group, k] for k in ('requests', 'bytes', 'repeat')))
    print('between_guest_read_MiB_min_inclusive max_exclusive repeated_B')
    for a, b in zip((0, 1, 4, 8, 16, 32, 64), (1, 4, 8, 16, 32, 64, 0)):
        print(a, b or 'inf', gaps[b])


if __name__ == '__main__':
    report(*map(Path, sys.argv[1:]))
