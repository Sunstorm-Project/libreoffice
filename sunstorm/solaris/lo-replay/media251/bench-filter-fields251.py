# SPDX-License-Identifier: MPL-2.0
"""Compare native discovery on identical workloads for field indexing or pending group storage."""
from pathlib import Path
from statistics import median
import os
import re
import subprocess
import sys


def measure(binary, root, groups=False):
    env = dict(os.environ, LD_LIBRARY_PATH='/tmp/check/instdir_for_build/program',
               CONFIGURATION_LAYERS=f'xcsxcu:{root.as_uri()} res:{root.as_uri()}',
               UBSAN_OPTIONS='halt_on_error=1')
    env.pop('SST251_UI_TRACE', None)
    report = subprocess.check_output([binary], env=env, text=True)
    calls, ticks, rate = map(int, re.search(
        r'^discovery requests (\d+) CPU ticks (\d+)/(\d+)$', report, re.M).groups())
    start, end, repeat = map(int, re.search(
        r'^native allocated bytes (\d+) (\d+) (\d+)$', report, re.M).groups())
    props = re.search(r'^live properties (\d+) \1 \1 (\d+)$', report, re.M)
    if not props or not (calls and rate and ticks and end == repeat):
        raise ValueError('unstable discovery results')
    if groups:
        match = re.search(r'^group storage initial requests (\d+) expanded bytes (\d+) group bytes (\d+)$',
                          report, re.M)
        if not match:
            raise ValueError('missing group storage counters')
        initial, expanded, size = map(int, match.groups())
        return initial, start, end, expanded, size, calls, 1000*ticks/rate, *map(int, props.groups())
    return calls, 1000*ticks/rate, end-start


def compare(before, old, after, new, groups=False, reuse=False):
    if groups and old != new:
        raise ValueError('use the same registry for both group layouts')
    data = {'prior': [], 'indexed': []}
    cases = [('prior', before, old), ('indexed', after, new)]
    for _ in range(10):
        for key, binary, root in cases:
            data[key].append(measure(binary, root, groups))
        cases.reverse()
    labels = ('requests', 'CPU ms', 'retained growth bytes')
    if groups:
        labels = ('initial requests', 'initial bytes', 'discovery bytes', 'expanded bytes',
                  'group size', 'discovery requests', 'discovery CPU ms', 'initial properties', 'expanded properties')
    for key, records in data.items():
        for label, column in zip(labels, zip(*records), strict=True):
            print(key, label, min(column), median(column), max(column))
    if groups:
        for i in (0, 1, 2):
            if max(r[i] for r in data['indexed']) >= min(r[i] for r in data['prior']):
                raise ValueError('no demonstrated reduction in '+labels[i])
        for i in (3, 4, 5):
            if max(r[i] for r in data['indexed']) > min(r[i] for r in data['prior']):
                raise ValueError('growth in '+labels[i])
        if reuse:
            # Only the explicit snapshot sharing trial may change object
            # counts. Its separate readers must agree on every logical field.
            populations = []
            for rows in data.values():
                distinct = {r[7:] for r in rows}
                if len(distinct) != 1:
                    raise ValueError('unstable property populations')
                populations.append(distinct.pop())
            if not all(0 < b < a for a, b in zip(*populations, strict=True)):
                raise ValueError('expected fewer retained properties at both stages')
        elif len({r[7:] for rows in data.values() for r in rows}) != 1:
            raise ValueError('different property populations')
    else:
        assert max(r[0] for r in data['indexed']) < min(r[0] for r in data['prior'])


if __name__ == '__main__':
    if sys.argv[1:2] == ['--reuse']:
        before, after, root, first, second = (Path(x).resolve(strict=True) for x in sys.argv[2:])
        if first.samefile(second) or before.samefile(after):
            raise ValueError('need independent control and candidate binaries')
        env = dict(os.environ, LD_LIBRARY_PATH='/tmp/check/instdir_for_build/program',
                   CONFIGURATION_LAYERS=f'xcsxcu:{root.as_uri()} res:{root.as_uri()}',
                   UBSAN_OPTIONS='halt_on_error=1')
        reference = subprocess.check_output([first], env=env)
        if not reference or reference != subprocess.check_output([second], env=env):
            raise ValueError('logical property values changed')
        compare(before, root, after, root, groups=True, reuse=True)
    elif sys.argv[1:2] == ['--groups']:
        before, after, root = (Path(x).resolve(strict=True) for x in sys.argv[2:])
        compare(before, root, after, root, groups=True)
    else:
        compare(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
