# SPDX-License-Identifier: MPL-2.0
"""Audit the final SS2 package against the identical build without service bindings."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
links = runpy.run_path(str(here/'service-bindings251.py'))
calls, audit, addr, Elf, check = (links[k] for k in ('calls', 'audit', 'addr', 'Elf', 'check'))
plt = runpy.run_path(str(here/'check-resident-calls251.py'))


def compare(control, candidate, out, *sdk):
    manifests = [addr['audit']['manifest'](p) for p in (control, candidate)]
    left, right = manifests
    check(left.keys() == right.keys(), 'package inventory')
    changed = {Path(k) for k in left if left[k] != right[k]}
    root = Path('libreoffice/program')
    blocks = {}
    total = writes = checked = 0
    for name, old, exe, excluded, targets, funcs, keep, rows in links['plan'](control/'tree', sdk):
        rel = root/name
        new = Elf((candidate/'tree'/rel).read_bytes())
        restored, count = calls['restore'](new, funcs)
        intermediate = Elf(restored)
        if count:
            total += plt['check_client'](name, intermediate, new, funcs, blocks)
        preserved = [r for r in rows if r[3] == keep]
        links['check_import'](new, targets, keep, rows)
        # A nonzero addend disqualifies the retained strong desktop reference.
        reloc = new.sec['.rela.dyn']
        offsets = range(reloc[4], reloc[4]+reloc[5], 12)
        pos = next(off for off in offsets if new.word(off) == preserved[0][0])
        damaged = plt['flip'](new, pos+11)
        plt['reject'](lambda: links['check_import'](damaged, targets, keep, rows),
                      'service no longer requires desktop')
        if len(rows) == len(preserved):
            check(restored == old.b, 'unexpected relocation changes')
        else:
            removed, pos, _ = audit['verify'](old, intermediate, exe, excluded | {keep})
            check(removed == len(rows)-len(preserved), 'unverified addresses')
            writes += removed
            try:
                audit['verify'](old, audit['flip'](intermediate, pos), exe, excluded | {keep})
            except ValueError as exc:
                check(str(exc) == 'wrong desktop address', exc)
            else:
                raise ValueError('changed destination accepted')
        if count or restored != old.b:
            changed.remove(rel)
            checked += 1
    check(not changed, ('unrelated package edits', changed))
    check((checked, total, writes) == (48, 7893, 12027), 'review service inventory')
    plt['assembly'](out, blocks)
    print(checked, 'services', total, 'calls', len(blocks), 'targets', writes, 'addresses')


if __name__ == '__main__':
    compare(*map(Path, sys.argv[1:]))
