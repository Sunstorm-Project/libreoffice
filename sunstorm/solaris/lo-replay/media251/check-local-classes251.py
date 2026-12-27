# SPDX-License-Identifier: MPL-2.0
"""Compare the complete SS2 package with the same links before local binding."""
from collections import Counter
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
    shared = runpy.run_path(str(here/'check-shared-classes251.py'))
    _, funcs = ops['classes']['calls']['inventory'](program)
    desktop = stage['Executable']((program/stage['main']).read_bytes())
    changes = {k for k in left if left[k] != right[k]}
    checked = set()
    coverage = Counter()
    flip, reject = audit['flip'], audit['reject']
    for name in cohort:
        rel = Path('libreoffice/program')/name
        old = stage['rel']['read_image'](program, name)
        prefix, slots = ops['eligible'](old, private)
        if not slots:
            continue
        new = stage['rel']['read_image'](candidate/'tree'/rel.parent, name)
        if name in stage['apps']:
            # Infer both inverse permutations, keeping the candidate's
            # relocation values intact for the full ownership checks below.
            restored = shared['restore_names'](old,shared['restore_symbols'](old,new))
            check(ops['classes']['editor_names'](restored,desktop,funcs).b == new.b,
                  'unexpected final editor layout')
            new = restored
        count, symbols = ops['verify'](old, new, private)
        if not checked:
            reject(lambda: ops['verify'](old, flip(new, old.sec['.text'][4]), private),
                   'changed outside local class relocations')
        # Independently reconstruct each new address from the named
        # definition and the original relocation. Challenge each kind
        # once with a competing provider and a changed addend.
        actual = {v:(j, d) for j, (v, _, d) in enumerate(
            ops['records'](new)[prefix:prefix + count], prefix)}
        for v, info, addend in ops['records'](old)[prefix:]:
            if v not in actual:
                continue
            i = info >> 8
            key = old.names[i]
            _, value, size, binding, other, section = old.sy[i]
            j, result = actual[v]
            check(section and not other and binding in (17, 33) and key in private
                  and result == value + addend and addend < size,
                  'unexpected local object resolution')
            if addend:
                kind = 'vtable-interior'
                check(key.startswith(b'_ZTV') and info & 255 == 3
                      and addend % 4 == 0 and 8 <= addend <= size - 4,
                      'misplaced address point')
            elif key.startswith((b'_ZTV', b'_ZTS', b'_ZTI')):
                kind = 'class'
            else:
                check(info & 255 == 20 and not addend, 'non-GOT storage binding')
                if addr['sequence_type'](key):
                    kind = 'sequence'
                    check(binding == 33 and size == 4 and value % 4 == 0
                          and list(old.sec)[section] == '.bss'
                          and sum(t == 1 and flags & 6 == 6 and va + length <= value <= va + mem - 4
                                  for t, _, va, _, length, mem, flags, _ in addr['loads'](old)) == 1,
                          'private sequence cache outside zero fill')
                    if not coverage[kind]:
                        runpy.run_path(str(here/'check-shared-classes251.py'))['check_sequence'](
                            old, {key:(value, 1)}, module=True)
                elif key.startswith(b'_ZTT'):
                    kind = 'vtt'
                    check(binding == 33 and size % 4 == value % 4 == 0
                          and list(old.sec)[section] == '.data.rel.ro', 'private VTT storage')
                else:
                    kind = 'guard' if key.startswith(b'_ZGVZ') else 'storage'
            if not coverage[kind]:
                reject(lambda: ops['verify'](old, new, private - {key}), 'local class count')
                offset = old.sec['.rela.dyn'][4] + 12*j + 11
                reject(lambda: ops['verify'](old, flip(new, offset), private),
                       'incorrect base-relative class address')
            coverage[kind] += 1
        checked.add(rel)
        print(name, count, symbols)
    print('verified private module slots', dict(coverage))
    check({'vtable-interior', 'storage', 'guard', 'class', 'sequence', 'vtt'} == set(coverage),
          'incomplete private object coverage')
    check(checked and checked == changes, 'unexpected private class package delta')


if __name__ == '__main__':
    compare(*map(Path, sys.argv[1:]))
