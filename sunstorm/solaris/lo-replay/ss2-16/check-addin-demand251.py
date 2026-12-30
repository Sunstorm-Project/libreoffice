# SPDX-License-Identifier: MPL-2.0
"""Exercise the cold and repeat provider boundaries independently of QEMU."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import runpy

ops = runpy.run_path(str(Path(__file__).with_name('check-addins251.py')))
providers, paths = ops['providers'], ops['libraries']
check = ops['check_requests']


def trace():
    rows = defaultdict(Counter)
    for index, name in enumerate(providers):
        rows['calc-'+name+'-hint'][paths[index]] = 4096
    return rows


def exercise(rows, pressure, split=False):
    out = StringIO()
    with redirect_stdout(out):
        check(rows, paths, pressure=pressure, split_binding=split)
    return out.getvalue().splitlines()


def reject(rows, pressure, message, split=False):
    try:
        exercise(rows, pressure, split)
    except ValueError as err:
        if err.args[0][0] != message:
            raise
    else:
        raise AssertionError(message)


for pressure in (False, True):
    exercise(trace(), pressure)
    for tag in ('calc-open', 'calc-first', 'calc-formula'):
        for path in paths:
            rows = trace()
            rows[tag][path] = 512
            reject(rows, pressure, 'unexpected early read')
    for index, name in enumerate(providers):
        rows = trace()
        rows['calc-'+name+'-hint'].clear()
        reject(rows, pressure, 'missing provider read')
        for step in ('hint','first','repeat'):
            for path in paths[index+1:len(providers)]:
                rows = trace()
                rows['calc-'+name+'-'+step][path] = 512
                reject(rows, pressure, 'unrequested provider read')

rows = trace()
rows['calc-analysis-repeat'][paths[0]] = 8192
rows['calc-analysis-repeat'][paths[-1]] = 1024
reject(rows, False, 'provider or reflection reread')
assert exercise(rows, True) == ['repeat_provider_bytes analysis 9216',
                               'repeat_provider_bytes date 0',
                               'repeat_provider_bytes pricing 0']
print('Early, missing, out-of-order and repeat provider checks passed')

rows = trace()
for path in paths[len(providers):]:
    rows['calc-analysis-first'][path] = 4096
exercise(rows, True, True)
for path in paths[len(providers):]:
    rows['calc-analysis-hint'][path] = 512
    reject(rows, True, 'early binding read', True)
    rows['calc-analysis-hint'][path] = 0
    rows['calc-analysis-first'][path] = 0
    reject(rows, True, 'missing first binding read', True)
    rows['calc-analysis-first'][path] = 4096
print('Cold tooltip and first execution boundaries passed')
