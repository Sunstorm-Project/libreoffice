"""Rank fixed UFS files by repeated traffic across a complete SS2 workload."""
import argparse
from collections import Counter
from pathlib import Path
import runpy

traffic = runpy.run_path(str(Path(__file__).with_name('suite-traffic251.py')))
apps = ('calc', 'writer', 'draw')
phases = (*traffic['stages'], 'between')


def report(path, vm, limit):
    # Keep the same accounting checks as the category report. Distinct paths
    # remain distinct even if they have the same basename.
    ranges = traffic['extents'](path, False)
    names = {}
    for row in path.read_text().splitlines():
        off, size, _, name = row.split('\t', 3)
        names[int(off)] = name
    files = [(off, end, names[off]) for off, end, _ in ranges]
    result = traffic['report'](vm, files, apps, False, emit=False)
    totals = Counter()
    by_app = {app: Counter() for app in apps}
    by_phase = {phase: Counter() for phase in phases}
    for (app, phase), counts in result.items():
        totals.update(counts)
        by_app[app].update(counts)
        by_phase[phase].update(counts)
    print('run', 'total_B', *apps, *phases, 'path', sep='\t')
    for name, size in totals.most_common(limit):
        print(vm.name, size, *(v[name] for v in by_app.values()),
              *(v[name] for v in by_phase.values()), name, sep='\t')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('map', type=Path)
    parser.add_argument('vm', type=Path)
    parser.add_argument('--limit', type=int, help='show only the largest traffic sources')
    args = parser.parse_args()
    report(args.map, args.vm, args.limit)
