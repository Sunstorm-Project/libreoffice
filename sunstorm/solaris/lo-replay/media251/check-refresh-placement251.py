# SPDX-License-Identifier: MPL-2.0
"""Check every presence mask for small selector permutations."""
from itertools import permutations
from pathlib import Path
import runpy

restrict = runpy.run_path(str(Path(__file__).with_name('refresh-placement251.py')))['restrict']
cases = 0
for n in range(1,7):
    prior = list(range(n))
    for selected in permutations(prior):
        for mask in range(1<<n):
            live = {k for k in prior if mask & (1<<k)}
            actual = restrict(prior,selected,live)
            # Independently splice each missing item out of its cycle.
            expected = list(selected)
            for k in set(prior)-live:
                i = expected.index(k)
                expected[i],expected[k] = expected[k],expected[i]
            assert actual==expected and sorted(actual)==prior
            assert all(actual[k]==k or k in live and actual[k] in live for k in prior)
            assert restrict(prior,actual,live)==actual
            cases += 1
for before,after in (([0,1],[1]),([0,1],[0,0]),([0,1],[1,2]),([0,0],[0,0])):
    try:
        restrict(before,after,set(before))
    except ValueError:
        continue
    raise AssertionError('accepted invalid order')
print(cases,'selector permutations and presence masks, four invalid inputs rejected')
