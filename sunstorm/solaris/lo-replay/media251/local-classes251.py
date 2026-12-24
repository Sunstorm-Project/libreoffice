# SPDX-License-Identifier: MPL-2.0
"""Resolve module-private SPARC class addresses in the closed SS2 package."""
from collections import Counter
from pathlib import Path
import runpy
import struct

here = Path(__file__).resolve().parent
classes = runpy.run_path(str(here/'shared-classes251.py'))
addr, stage, check = (classes[k] for k in ('addr', 'stage', 'check'))
resolve = runpy.run_path(str(here/'check-shared-classes251.py'))['resolve']
relative_count = 0x6ffffff9


def owners(tree, sdk):
    program, cohort, _ = classes['clients'](tree, sdk)
    # Even an undefined reference in another program or provider excludes
    # a name. Include both SAL paths, standalone executables and SDK closure.
    outside = addr['scope'](tree, sdk, compared=cohort, include_refs=True)
    _, utilities = classes['services']['utilities'](tree, program, include_refs=True)
    outside.update(utilities)
    outside.update(addr['Executable']((program/stage['main']).read_bytes()).names)
    outside.update(classes['tables'])
    counts = Counter()
    for name in sorted(cohort):
        image = stage['rel']['read_image'](program, name)
        counts.update(image.names)
    return program, sorted(cohort), {key for key, n in counts.items()
                                     if key and n == 1 and key not in outside}


def eligible(image, private):
    exported, blocked = classes['inventory'](image)
    targets = {key:(value, 1) for key, (value, _) in exported.items()
               if key in private and key not in blocked and not addr['sequence_type'](key)}
    # Convert only whole runs. In particular, a vtable address point with
    # a nonzero adjustment keeps its original loader semantics.
    slots = {v:(value, key) for v, _, value, key in
             addr['slots'](image, targets, shared_classes=True)}
    prefix, runs = stage['rel']['groups'](image)
    changes = {}
    for index, run in runs.items():
        if all(v in slots for v, _ in run):
            changes.update((v, slots[v]) for v, _ in run)
    return prefix, changes


def records(image):
    return list(struct.iter_unpack('>III', image.bytes('.rela.dyn')))


def verify(before, after, private):
    # Check every byte apart from the RELA records and their prefix count.
    tags = addr['layout'](before)
    newtags = addr['layout'](after)
    prefix, changes = eligible(before, private)
    count, pos = tags[relative_count]
    check(changes and count == prefix and newtags[relative_count] ==
          (prefix + len(changes), pos), 'local class count')
    a, size = before.sec['.rela.dyn'][4:6]
    restored = bytearray(after.b)
    restored[a:a+size] = before.bytes('.rela.dyn')
    struct.pack_into('>I', restored, pos, count)
    check(restored == before.b, 'changed outside local class relocations')
    old, new = records(before), records(after)
    check(new[:prefix] == old[:prefix] and
          new[prefix+len(changes):] == [r for r in old[prefix:] if r[0] not in changes],
          'unrelated loader record moved')
    # Resolve by walking the original SysV chain independently of the plan.
    # All selected destinations are zero-seeded, writable, aligned words.
    expected = {}
    for v, info, addend in old[prefix:]:
        if v not in changes:
            continue
        key = before.names[info >> 8]
        check(not addend and info & 255 in (3, 20) and key in private,
              'nonlocal class reference')
        expected[v] = resolve(before, key)
    actual = new[prefix:prefix+len(changes)]
    check(all(info == 22 for _, info, _ in actual)
          and {v:d for v, _, d in actual} == expected
          and len(expected) == len(actual), 'incorrect base-relative class address')
    check(after.now < before.now and before.imports(before.now) == after.imports(after.now),
          'unexpected change to external imports')
    return len(actual), len(before.now - after.now)


def prepare(tree, sdk):
    program, cohort, private = owners(tree, sdk)
    totals = Counter()
    for name in cohort:
        image = stage['rel']['read_image'](program, name)
        tags = addr['layout'](image)
        prefix, changes = eligible(image, private)
        if not changes:
            continue
        rows = records(image)
        # The existing prefix and relative run initializer remain intact.
        # R_SPARC_RELATIVE uses the loaded base plus the link-time address.
        converted = [(v, 22, changes[v][0]) for v, _, _ in rows if v in changes]
        remaining = [r for r in rows[prefix:] if r[0] not in changes]
        check(remaining, 'empty symbolic suffix')
        data = bytearray(image.b)
        off = image.sec['.rela.dyn'][4] + prefix*12
        for v, info, addend in converted + remaining:
            struct.pack_into('>III', data, off, v, info, addend)
            off += 12
        struct.pack_into('>I', data, tags[relative_count][1], prefix+len(converted))
        result = bytes(data)
        slots, names = verify(image, stage['Elf'](result), private)
        totals.update(files=1, slots=slots, names=names)
        print(name, 'module-relative slots', slots, 'fewer eager names', names)
        yield name, result
    check(totals['names'], 'no local class bindings')
    print('local class totals', dict(totals))
