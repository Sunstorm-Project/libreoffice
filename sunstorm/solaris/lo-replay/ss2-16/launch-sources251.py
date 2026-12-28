# SPDX-License-Identifier: MPL-2.0
"""Attribute repeated installation reads by launch interval and file offset.

Shared bytes count only sectors fetched repeatedly by each editor in the
same interval and repeat category, pooling open and reopen after accounting
for first reads separately. Reads include prefetch and cannot prove execution.
"""
from collections import Counter, defaultdict
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
launch = runpy.run_path(str(here/'launch-intervals251.py'))
core = runpy.run_path(str(here/'core-traffic251.py'))
prefix = launch['prefix']
apps = launch['shared']['apps']


def measure(blockmap, vm, image, link, constants=None):
    if image.name != 'soffice.bin':
        raise ValueError('expected soffice.bin')
    data = image.read_bytes()
    sections, objects = core['layout'](data, link)
    if constants is not None:
        api = runpy.run_path(str(here.parent/'media251/constant-owners251.py'))
        owners = api['read'](data, constants)
    counts = defaultdict(Counter)

    def record(tag, index, reason, kind, size):
        name, offset = kind
        counts[index, reason, name][offset, tag.split('-', 1)[0]] += size

    rows = launch['measure'](blockmap, vm, on_repeat=record)
    result = Counter()
    totals = Counter()
    for (index, reason, name), reads in counts.items():
        for app in apps:
            offsets = defaultdict(Counter)
            for (pos, editor), size in reads.items():
                if editor != app:
                    continue
                shared = all((pos, other) in reads for other in apps)
                offsets[shared][pos, launch['sector']] += size
                totals[index, reason, app] += size
            for shared, spans in offsets.items():
                key = index, reason, shared, app
                if name == prefix+'program/soffice.bin':
                    parts = core['attribute'](sections, spans)
                    units = core['attribute'](objects, spans)
                    units.pop('[outside]', None)
                    if sum(units.values()) != parts.pop('.text', 0):
                        raise ValueError('text attribution mismatch')
                    for unit, size in units.items():
                        result[key + ('text', unit.split('/objects/')[-1])] += size
                    if constants is not None:
                        costs = core['attribute'](owners,spans)
                        costs.pop('[outside]',None)
                        for section in api['kinds']:
                            if sum(v for (k,_),v in costs.items() if k==section)!=parts.pop(section,0):
                                raise ValueError('constant attribution mismatch')
                        for (section,unit),size in costs.items():
                            result[key+(section,unit)] += size
                    for section, size in parts.items():
                        result[key + ('section', section)] += size
                else:
                    result[key + ('file', name[len(prefix):])] += sum(spans.values())
    for app in apps:
        for index in range(len(launch['intervals'])):
            for reason in ('within', 'return'):
                expected = sum(rows[app+'-'+phase][index][reason] for phase in ('open', 'reopen'))
                if totals[index, reason, app] != expected:
                    raise ValueError((app, index, reason, expected))
    if sum(result.values()) != sum(totals.values()):
        raise ValueError('lost installed bytes')
    return result


if __name__ == '__main__':
    print('interval', 'repeat', 'shared', 'app', 'kind', 'source', 'bytes', sep='\t')
    for (index, *key), size in sorted(measure(*map(Path, sys.argv[1:])).items()):
        print(launch['intervals'][index], *key, size, sep='\t')
