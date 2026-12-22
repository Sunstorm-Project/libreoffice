# SPDX-License-Identifier: MPL-2.0
"""Native ASan allocation and CPU measurements, one component at a time."""
from pathlib import Path
from statistics import median
import os
import subprocess
import sys

prior, old, trial, new = (Path(p).resolve() for p in sys.argv[1:])
for module, targets in [('Writer', ('Wizards','MailMergeWizard','Insert')),
                        ('Calc', ('UnitConversion',)), ('Impress', ('MultiPaneGUI',))]:
    samples = {'prior': [], 'trial': []}
    cases = [('prior',prior,old), ('trial',trial,new)]
    for i in range(10):
        for key, test, root in cases:
            out = subprocess.check_output([test,'--cost',root,module,*targets], text=True,
                                          env=dict(os.environ, UBSAN_OPTIONS='halt_on_error=1'))
            rows = [r.split() for r in out.splitlines()]
            assert [r[0] for r in rows] == ['parent','first','repeat']
            assert rows[1][1:3] == rows[2][1:3]
            samples[key].append([float(x) for r in rows for x in r[1:]])
        cases.reverse()
    for key, values in samples.items():
        cols = list(zip(*values, strict=True))
        for pos in (0,1,3,4):
            assert min(cols[pos]) == max(cols[pos]), (module,key,pos,cols[pos])
        print(module, key, 'nodes bytes CPU-ms for parent, first, repeat',
              *[round(median(c),4) for c in cols])
