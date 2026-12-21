# SPDX-License-Identifier: MPL-2.0
"""Compare native discovery on identical workloads with the 349 and 350 outputs."""
from pathlib import Path
from statistics import median
import os
import re
import subprocess
import sys


def measure(binary, root):
    env = dict(os.environ, LD_LIBRARY_PATH='/tmp/check/instdir_for_build/program',
               CONFIGURATION_LAYERS=f'xcsxcu:{root.as_uri()} res:{root.as_uri()}',
               UBSAN_OPTIONS='halt_on_error=1')
    env.pop('SST251_UI_TRACE', None)
    report = subprocess.check_output([binary], env=env, text=True)
    calls, ticks, rate = map(int, re.search(
        r'^discovery requests (\d+) CPU ticks (\d+)/(\d+)$', report, re.M).groups())
    start, end, repeat = map(int, re.search(
        r'^native allocated bytes (\d+) (\d+) (\d+)$', report, re.M).groups())
    assert re.search(r'^live properties (\d+) \1 \1 \d+$', report, re.M)
    assert calls and rate and ticks and end == repeat
    return calls, 1000*ticks/rate, end-start


def compare(before, old, after, new):
    data = {'prior': [], 'indexed': []}
    cases = [('prior', before, old), ('indexed', after, new)]
    for _ in range(10):
        for key, binary, root in cases:
            data[key].append(measure(binary, root))
        cases.reverse()
    for key, records in data.items():
        for label, column in zip(('requests', 'CPU ms', 'retained growth bytes'),
                                 zip(*records), strict=True):
            print(key, label, min(column), median(column), max(column))
    assert max(r[0] for r in data['indexed']) < min(r[0] for r in data['prior'])


if __name__ == '__main__':
    compare(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
