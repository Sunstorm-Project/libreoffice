# SPDX-License-Identifier: MPL-2.0
"""Compare the complete SS2 package with the same links before local binding."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'local-classes251.py'))
check, stage, addr = (ops[k] for k in ('check', 'stage', 'addr'))
manifest = runpy.run_path(str(here/'check-program251.py'))['manifest']
audit = ops['classes']['audit']


def compare(control, candidate, *sdk):
    left, right = map(manifest, (control, candidate))
    check(left.keys() == right.keys() and all(left[k][1] == right[k][1] for k in left),
          'inventory or mode change')
    program, cohort, private = ops['owners'](control/'tree', sdk)
    changes = {k for k in left if left[k] != right[k]}
    checked = set()
    for name in cohort:
        rel = Path('libreoffice/program')/name
        old = stage['rel']['read_image'](program, name)
        prefix, slots = ops['eligible'](old, private)
        if not slots:
            continue
        new = stage['rel']['read_image'](candidate/'tree'/rel.parent, name)
        count, symbols = ops['verify'](old, new, private)
        if not checked:
            # A wrong addend, a text edit and a newly competing provider
            # must each fail even when the ELF and all sizes are valid.
            flip, reject = audit['flip'], audit['reject']
            offset = old.sec['.rela.dyn'][4] + 12*prefix + 11
            reject(lambda: ops['verify'](old, flip(new, offset), private),
                   'incorrect base-relative class address')
            reject(lambda: ops['verify'](old, flip(new, old.sec['.text'][4]), private),
                   'changed outside local class relocations')
            key = next(iter(slots.values()))[1]
            reject(lambda: ops['verify'](old, new, private - {key}), 'local class count')
        checked.add(rel)
        print(name, count, symbols)
    check(checked and checked == changes, 'unexpected private class package delta')


if __name__ == '__main__':
    compare(*map(Path, sys.argv[1:]))
