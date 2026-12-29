# SPDX-License-Identifier: MPL-2.0
"""Check a complete SS2 desktop lookup stage against the preceding service-bound tree."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'desktop-lookups251.py'))
bound = runpy.run_path(str(here/'bound-layout251.py'))
audit, probes, priority, check, main, Executable = (
    ops[k] for k in ('audit', 'probes', 'priority', 'check', 'main', 'Executable'))


def compare(old, new, program):
    _, targets = bound['calls']['inventory'](program)
    for app in bound['stage']['apps']:
        image = bound['stage']['Elf']((program/app).read_bytes())
        streams = bound['streams'](image, targets)
        for size in (4096, 8192):
            for reverse in (False, True):
                a, b = [bound['combined'](exe, image, streams, reverse, size)
                        for exe in (old, new)]
                for key in a:
                    check(all(y <= x for x, y in zip(a[key], b[key], strict=True)),
                          ('combined regression', app, size, key, a[key], b[key]))
                    print(app, size, *key, a[key], b[key])


def verify(control, candidate, *sdk):
    manifest = ops['manifest']
    left, right = map(manifest, (control, candidate))
    rel = Path('libreoffice/program')/main
    check(left.keys() == right.keys() and {k for k in left if left[k] != right[k]} == {rel},
          'unexpected package edits')
    old, new = [Executable((root/'tree'/rel).read_bytes()) for root in (control, candidate)]
    program = (control/'tree'/rel).parent
    # Undo just the hash edits in the shipped file before decoding its new GOT.
    data = bytearray(new.b)
    pos, size = old.sec['.hash'][4:6]
    data[pos:pos+size] = old.bytes('.hash')
    placed = Executable(bytes(data))
    expected, excluded, rows = ops['storage'](control/'tree', sdk, old)
    check(placed.b == expected.b, 'unexpected storage change')
    count, offset, i = audit['verify'](old, placed, old, excluded, private_storage=True)
    check(count == len(rows) and count > 0, 'missing private addresses')
    for label, damaged, blocked in (
            ('wrong desktop address', audit['flip'](placed, offset), excluded),
            ('unrelated image change', audit['flip'](placed, placed.sec['.text'][4]), excluded),
            ('ineligible symbol or relocation', placed, excluded | {old.names[i]})):
        audit['reject'](lambda: audit['verify'](old, damaged, old, blocked,
                                                private_storage=True), label)

    runs = probes['streams'](program, placed)
    demand = ops['requests'](program, placed, runs)
    priority['verify'](placed, new, demand)
    check(priority['generate'](new, demand).b == new.b, 'unstable hash order')
    audit['reject'](lambda: priority['verify'](placed, old, demand), 'changed outside chains')
    audit['reject'](lambda: priority['verify'](placed, placed, demand),
                    'wrong membership or priority')
    # Every colliding spelling keeps its full ordered list of symbol indices.
    # In a modified bucket, every requested spelling can only move earlier.
    def index(e):
        result = {}
        for key, chain in e.chains():
            for rank, j in enumerate(chain):
                result.setdefault((key, e.names[j]), []).append((j, rank))
        return result
    before, after = map(index, (placed, new))
    check(before.keys() == after.keys(), 'lookup membership')
    for key, name in before:
        for (x, a), (y, b) in zip(before[key, name], after[key, name], strict=True):
            check(x == y and (name not in demand or b <= a), 'changed lookup precedence')
    prior = probes['streams'](program, old)
    for name in prior:
        a, b = [list(probes['lookup']['walk'](e, stream))
                for e, stream in ((old, prior[name]), (new, runs[name]))]
        if name in ('calls', 'optional') or name in (app+'-calls' for app in bound['stage']['apps']):
            check(a == b, 'changed desktop, editor or provider probe')
        check(len(b) <= len(a), ('more comparisons', name))
        print(name, 'probes', len(a), len(b))
    compare(old, new, program)
    print('desktop non-PLT writes and 4 KiB target pages',
          audit['core']['writes'](old), audit['core']['writes'](new))


if __name__ == '__main__':
    verify(*map(Path, sys.argv[1:]))
