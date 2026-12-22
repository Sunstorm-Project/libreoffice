# SPDX-License-Identifier: MPL-2.0
"""Measure distinct installation bytes fetched between reads of the same sector.

Only disk requests are visible. This includes read-ahead, omits resident
accesses and excludes swap, other processes' data and the OS outside the
installation. Do not translate distances into additional RAM required.
"""
from collections import Counter
from pathlib import Path
import runpy
import sys

shared = runpy.run_path(str(Path(__file__).with_name('shared-reads251.py')))
traffic = shared['reuse']['traffic']
sector, mib, prefix = (shared[k] for k in ('sector', 'mib', 'prefix'))
labels = tuple(a+'-'+p for a, p in shared['launches'])


def sweep(stream, active_only):
    # A Fenwick tree holds one mark at each sector's most recent position.
    # The marks after the previous occurrence count distinct intervening
    # sectors. Start a new tree at each launch, including each reopen.
    last = {}
    tree = [0]*(1+len(stream))
    remaining = Counter(stream) if active_only else None
    marked = 0

    def update(pos, value):
        while pos < len(tree):
            tree[pos] += value
            pos += pos & -pos

    for i, key in enumerate(stream, 1):
        prev = last.get(key, 0)
        n = marked
        pos = prev
        while pos:
            n -= tree[pos]
            pos -= pos & -pos
        yield key, prev, n
        if prev:
            update(prev, -1)
            marked -= 1
        if active_only:
            remaining[key] -= 1
        if not active_only or remaining[key]:
            update(i, 1)
            marked += 1
        last[key] = i


def distances(stream):
    hist = Counter()
    for _, prev, n in sweep(stream, False):
        if prev:
            hist[n*sector] += sector
    if len(set(stream))*sector + sum(hist.values()) != len(stream)*sector:
        raise ValueError('inconsistent repeat counts')

    # For each intervening sector, count every open interval in which
    # this is its first appearance. A mark is active only when that
    # sector has another occurrence. The two sums must agree exactly.
    files = Counter()
    for (name, _), _, n in sweep(stream, True):
        files[name] += n*sector
    if sum(files.values()) != sum(k*(v//sector) for k, v in hist.items()):
        raise ValueError('inconsistent interval attribution')
    return hist, files


def collect(blockmap, vm):
    ranges = shared['reuse']['sector_ranges'](blockmap)
    streams = {tag: [] for tag in labels}

    def record(tag, kind, start, size):
        if tag not in streams or not isinstance(kind, tuple) or not kind[0].startswith(prefix):
            return
        if start % sector or size != sector:
            raise ValueError(('partial sector', tag, kind))
        streams[tag].append(kind)

    traffic['report'](vm, ranges, shared['apps'], False, emit=False, on_span=record)
    if not all(streams.values()):
        raise ValueError('missing installation reads')
    return streams


def report(streams):
    cuts = [n*mib//2 for n in (1, 2, 4, 8, 12, 16, 24, 32)]
    print('launch read_B repeat_B', *('below_'+str(n//1024)+'KiB' for n in cuts))
    combined = Counter()
    files = Counter()
    total = 0

    def show(label, size, hist):
        print(label, size, sum(hist.values()),
              *(sum(v for gap, v in hist.items() if gap < limit) for limit in cuts))

    for tag in labels:
        stream = streams[tag]
        hist, spans = distances(stream)
        files.update(spans)
        size = len(stream)*sector
        show(tag, size, hist)
        total += size
        combined.update(hist)
    show('total', total, combined)
    count = sum(combined.values())//sector
    if count:
        print('mean_intervening_KiB', round(sum(files.values())/count/1024, 2))
        for name, size in files.most_common(12):
            print(round(size/count/1024, 2), name[len(prefix):])


if __name__ == '__main__':
    report(collect(*map(Path, sys.argv[1:])))
