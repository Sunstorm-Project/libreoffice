"""Rank fixed UFS files by repeated traffic across a complete SS2 workload."""
import argparse
from collections import Counter
from pathlib import Path
import runpy

traffic = runpy.run_path(str(Path(__file__).with_name('suite-traffic251.py')))
apps = ('calc', 'writer', 'draw')
phases = (*traffic['stages'], 'between')


def report(path, vm, limit, through='draw', providers=False):
    # Keep the same accounting checks as the category report. Distinct paths
    # remain distinct even if they have the same basename.
    ranges = traffic['extents'](path, False)
    names = {}
    for row in path.read_text().splitlines():
        off, size, _, name = row.split('\t', 3)
        names[int(off)] = name
    files = [(off, end, names[off]) for off, end, _ in ranges]
    selected = apps[:apps.index(through)+1]
    result = traffic['report'](vm, files, selected, False, emit=False)
    if providers:
        # Include installed providers with zero observed disk reads. Neither
        # cached access nor speculative filesystem reads prove service use.
        targets = sorted({name for name in names.values()
                          if name.startswith(traffic['prefix'])
                          and Path(name).name.startswith(('libsst', 'libicu', 'libnss',
                                                         'libsmime', 'libpng', 'libdb'))})
        if not targets:
            raise ValueError('no provider paths in UFS map')
        print('run', 'app', 'total_B', *phases, 'path', sep='\t')
        for app in selected:
            for name in targets:
                sizes = [result[app, phase][name] for phase in phases]
                print(vm.name, app, sum(sizes), *sizes, name, sep='\t')
        return
    totals = Counter()
    by_app = {app: Counter() for app in selected}
    by_phase = {phase: Counter() for phase in phases}
    for (app, phase), counts in result.items():
        totals.update(counts)
        by_app[app].update(counts)
        by_phase[phase].update(counts)
    print('run', 'total_B', *selected, *phases, 'path', sep='\t')
    for name, size in totals.most_common(limit):
        print(vm.name, size, *(v[name] for v in by_app.values()),
              *(v[name] for v in by_phase.values()), name, sep='\t')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('map', type=Path)
    parser.add_argument('vm', type=Path)
    parser.add_argument('--through', choices=apps, default='draw')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--limit', type=int, help='show only the largest traffic sources')
    mode.add_argument('--providers', action='store_true',
                      help='per-app disk reads for selected provider families, including zeros')
    args = parser.parse_args()
    report(args.map, args.vm, args.limit, args.through, args.providers)
