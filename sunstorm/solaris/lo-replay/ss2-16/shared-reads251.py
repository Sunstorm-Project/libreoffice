# SPDX-License-Identifier: MPL-2.0
"""Locate installation ranges repeatedly fetched by different editors.

The observations include read-ahead. These are file-offset overlaps,
not execution counts, memory-residency measurements or predicted savings.
"""
from collections import Counter
from pathlib import Path
import runpy
import sys

root = Path(__file__).resolve().parent
reuse = runpy.run_path(str(root/'startup-reuse251.py'))
apps = reuse['apps']
sector = reuse['sector']
prefix = reuse['traffic']['prefix'] + 'libreoffice/'
launches = tuple((a, p) for a in apps for p in ('open', 'reopen'))
page = 4096
mib = 1024**2


def summarize(files):
    # Each sector gets a separate first fetch on every launch. Only after
    # subtracting it do we aggregate bytes into 4 KiB file ranges.
    by_app = {app: Counter() for app in apps}
    hits = Counter()
    all_repeats = Counter()
    total = first = 0
    observed = set()
    for name, sizes in files.items():
        if not name.startswith(prefix):
            continue
        for (app, phase, offset), size in sizes.items():
            if ((app, phase) not in launches or offset < 0 or offset % sector or
                    size < sector or size % sector):
                raise ValueError((name, app, phase, offset, size))
            observed.add((app, phase))
            total += size
            first += sector
            if size > sector:
                key = (name[len(prefix):], offset)
                hits[key] += 1
                all_repeats[key] += size-sector
                by_app[app][key[0], offset//page] += size-sector
    if observed != set(launches):
        raise ValueError('missing launch')
    distribution = Counter()
    common = Counter()
    for key, count in hits.items():
        distribution[count] += all_repeats[key]
        if count == len(launches):
            common[key[0]] += all_repeats[key]
    if sum(distribution.values()) != total-first:
        raise ValueError('reread count mismatch')
    return total, first, by_app, distribution, common, hits


def predict(by_app, count):
    # Select only from the two other editors. Score a range by the smaller
    # of their repeat totals so a single application cannot dominate.
    for app, target in by_app.items():
        left, right = (by_app[a] for a in apps if a != app)
        overlap = left & right
        ordered = sorted(overlap, key=lambda k: (-overlap[k], k))
        selected = ordered[:count]
        yield app, sum(target[k] for k in selected), sum(target.values()), selected


def categories(files, hits, tree):
    parse = runpy.run_path(str(root/'core-traffic251.py'))['sections']
    lookup = runpy.run_path(str(root/'pressure-curve251.py'))['lookup']
    totals, common = Counter(), Counter()
    for name, sizes in files.items():
        if not name.startswith(prefix):
            continue
        rel = name[len(prefix):]
        if Path(rel).is_absolute() or '..' in Path(rel).parts:
            raise ValueError(name)
        data = (tree/'libreoffice'/rel).read_bytes()
        spans = []
        if data.startswith(b'\x7fELF'):
            spans = sorted(parse(data))
            if any(b > x for (_, b, _), (x, _, _) in zip(spans, spans[1:])):
                raise ValueError(('overlapping sections', name))
        repeats = Counter()
        for (_, _, pos), size in sizes.items():
            repeats[pos] += size//sector - 1
        # Sectors may contain bytes from two sections. Include inter-section
        # gaps and UFS tail padding in other, as in the pressure curve.
        start = 0
        for pos, n in sorted(repeats.items()):
            if not n:
                continue
            while start < len(spans) and spans[start][1] <= pos:
                start += 1
            amounts = Counter(other=sector)
            for j in range(start, len(spans)):
                lo, hi, tag = spans[j]
                if lo >= pos+sector:
                    break
                key = 'lookup' if tag in lookup else {'.text':'code', '.rodata':'rodata'}.get(tag)
                if key:
                    length = min(hi, pos+sector) - max(lo, pos)
                    amounts[key] += length
                    amounts['other'] -= length
            for key, length in amounts.items():
                totals[key] += n*length
                if hits[rel, pos] == len(launches):
                    common[key] += n*length
    return totals, common


def report(files, tree):
    total, first, by_app, distribution, common, hits = summarize(files)
    print('read and repeat bytes', total, total-first)
    print('repeat-launch-count  distinct-KiB  repeated-MiB')
    hist = Counter(hits.values())
    for n in range(1, len(launches)+1):
        print(n, hist[n]*sector/1024, round(distribution[n]/mib, 3))
    totals, shared = categories(files, hits, tree)
    if sum(totals.values()) != total-first or sum(shared.values()) != distribution[len(launches)]:
        raise ValueError('section attribution mismatch')
    print('section  repeated-B  shared-repeated-B')
    for key in sorted(totals):
        print(key, totals[key], shared[key])
    print('repeated in all six, MiB by file')
    for name, size in common.most_common(15):
        print(round(size/mib, 3), name)
    print('KiB selected  held-out editor  overlap-MiB  percent-of-repeats')
    for kib in (128, 256, 512, 1024, 2048, 4096, 8192):
        matched = 0
        counts = []
        for app, size, repeated, selected in predict(by_app, kib*1024//page):
            counts.append(len(selected)*page//1024)
            pct = round(100*size/repeated, 2) if repeated else '-'
            print(counts[-1], app, round(size/mib, 3), pct)
            matched += size
        pct = round(100*matched/(total-first), 2) if total > first else '-'
        print(f'{kib} limit', 'combined', round(matched/mib, 3), pct,
              'selected', min(counts), max(counts))


if __name__ == '__main__':
    blockmap, vm, tree = map(Path, sys.argv[1:])
    report(reuse['measure'](blockmap, vm, launch_only=True), tree)
