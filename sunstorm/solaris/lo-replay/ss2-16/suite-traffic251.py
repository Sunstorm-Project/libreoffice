"""Account for each UFS read in completed suite workloads, including swap.

A swap offset can be reused. The swap total describes disk traffic only.
"""
import argparse
from bisect import bisect_right
from collections import Counter
from pathlib import Path
import runpy

read_samples = runpy.run_path(str(Path(__file__).with_name('paired-io251.py')))['read_samples']
stages = {
    'open': ['open'],
    'edit': ['first', 'formula', 'edit', 'break', 'second', 'select'],
    'scroll': ['home', 'down', 'back'],
    'save': ['save'],
    'exit': ['open-exit', 'reopen-exit'],
    'reopen': ['reopen', 'end'],
}
categories = ('swap', 'core', 'modules', 'cpp', 'sal', 'package', 'usr', 'other')
prefix = '/export/home/lo37/'


def category(path):
    if path == '[swap]':
        return 'swap'
    if path.startswith('/usr/'):
        return 'usr'
    if not path.startswith(prefix):
        return 'other'
    name = path.rsplit('/', 1)[-1]
    # Count both halves so moving the desktop into the executable cannot
    # turn core traffic into unrelated package traffic.
    if name in ('libsofficeapp.so', 'soffice.bin'):
        return 'core'
    if name in ('libswlo.so', 'libsclo.so', 'libsdlo.so'):
        return 'modules'
    if name == 'libstdc++.so.6':
        return 'cpp'
    if name == 'libuno_sal.so.3':
        return 'sal'
    return 'package'


def extents(path, require_pipewake):
    ranges = []
    for line in path.read_text().splitlines():
        start, size, _, name = line.split('\t', 3)
        kind = category(name)
        if require_pipewake and kind == 'sal' and name != prefix+'pipewake/libuno_sal.so.3':
            kind = 'inactive_sal'
        ranges.append((int(start), int(start)+int(size), kind))
    ranges.sort()
    if any(a >= b for a, b, _ in ranges) or any(a[1] > b[0] for a,b in zip(ranges, ranges[1:])):
        raise ValueError('invalid extent map')
    if not set(categories[:-1]).issubset({c for _, _, c in ranges}):
        raise ValueError('expected the lo37 UFS map including swap')
    return ranges


def read(stream):
    row = next(stream).split()
    if row[0] != 'blk_co_preadv' or row[5] != 'offset' or row[7] != 'bytes':
        raise ValueError(row)
    return int(row[6]), int(row[8])


def report(vm, ranges, apps, require_pipewake, emit=True, *, split_navigation=False, on_checkpoint=None,
           on_span=None, on_request=None, service_survey=False):
    groups = stages
    if split_navigation:
        groups = {}
        for phase, steps in stages.items():
            if phase == 'scroll':
                groups.update({step: [step] for step in steps})
            else:
                groups[phase] = steps
    starts = [a for a, _, _ in ranges]
    markers = {}
    for label, sample in read_samples(vm/'symbol-io.tsv'):
        markers[label] = sample
    last = apps[-1]+'-reopen-exit'
    if last not in markers:
        raise ValueError('missing '+last)
    if service_survey:
        # The three untitled launches each have their own start marker.
        # Include the gap to file open separately from both launches.
        groups = {'new':['new'], 'new-exit':['new-exit'], 'before-open':['open-start'], **groups}
        del groups['exit']
        groups.update({'open-exit':['open-exit'], 'reopen-exit':['reopen-exit']})
        for app in apps:
            keys = [k for k in markers if k.startswith(app+'-')]
            first = [app+'-'+k for k in ('new-start','new','new-exit','open-start','open')]
            if keys[:5] != first:
                raise ValueError(('incomplete service survey',app))
    totals = {}
    index = count = 0
    with (vm/'reads.trace').open() as stream:
        if read(stream) != (0, 512):
            raise ValueError('missing label probe')
        for tag, (_, size, _, ops, _) in markers.items():
            values = Counter()
            while index < ops:
                off, length = read(stream)
                if on_request is not None:
                    on_request(tag, off, length)
                index += 1
                count += length
                end = off+length
                while off < end:
                    i = bisect_right(starts, off)-1
                    if i >= 0 and off < ranges[i][1]:
                        _, boundary, kind = ranges[i]
                        stop = min(end, boundary)
                    else:
                        kind = 'other'
                        stop = min(end, starts[i+1]) if i+1 < len(starts) else end
                    if on_span is not None:
                        on_span(tag, kind, off, stop-off)
                    values[kind] += stop-off
                    off = stop
            if count != size:
                raise ValueError((tag, count, size))
            if on_checkpoint is not None:
                on_checkpoint(tag, values.copy())
            app, step = tag.split('-', 1)
            if app in apps and step != ('new-start' if service_survey else 'open-start'):
                if step == 'reopen-start':
                    group = 'between'
                else:
                    group, = [g for g, steps in groups.items() if step in steps]
                totals.setdefault((app, group), Counter()).update(values)
            if tag == last:
                break
    for app in apps:
        total = Counter()
        for phase in (*groups, 'between'):
            values = totals[app, phase]
            if require_pipewake and (values['inactive_sal'] or
                    (phase in ('open', 'reopen') and not values['sal'])):
                raise ValueError((app, phase, 'expected only pipewake SAL reads'))
            total.update(values)
            if emit:
                print(vm.name, app, phase, sum(values.values()), *(values[k] for k in categories))
        start = app+('-new-start' if service_survey else '-open-start')
        expected = markers[app+'-reopen-exit'][1]-markers[start][1]
        if sum(total.values()) != expected:
            raise ValueError(app)
        if emit:
            print(vm.name, app, 'total', expected, *(total[k] for k in categories))
    return totals


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('map', type=Path)
    parser.add_argument('vm', nargs='+', type=Path)
    parser.add_argument('--through', choices=('calc','writer','draw'), default='draw')
    parser.add_argument('--require-pipewake', action='store_true')
    parser.add_argument('--split-navigation', action='store_true',
                        help='report Home setup, Page Down and return separately')
    opts = parser.parse_args()
    apps = ['calc','writer','draw']
    ranges = extents(opts.map, opts.require_pipewake)
    print('run app phase read_bytes', *categories)
    for vm in opts.vm:
        report(vm, ranges, apps[:apps.index(opts.through)+1], opts.require_pipewake,
               split_navigation=opts.split_navigation)
