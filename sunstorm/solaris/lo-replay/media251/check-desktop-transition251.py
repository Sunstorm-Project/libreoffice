# SPDX-License-Identifier: MPL-2.0
"""Check two SS2 program directories after a desktop-only change."""
from collections import Counter
from pathlib import Path
import runpy
import struct
import sys

here = Path(__file__).resolve().parent
calls = runpy.run_path(str(here/'resident-calls251.py'))
core = runpy.run_path(str(here/'check-resident-core251.py'))
stage = calls['stage']
check, Elf, main = (stage[k] for k in ('check', 'Elf', 'main'))


def symbols(exe):
    return Counter((name, info, visibility, bool(section), stage['version'](exe, i))
                   for i, (name, (_, _, _, info, visibility, section))
                   in enumerate(zip(exe.names, exe.sy, strict=True)))


def addresses(before, after, model_flags=False):
    # Match by spelling. The original relocation supplies any vtable offset.
    def definitions(exe):
        result = {}
        for name, (_, value, _, _, visibility, section) in zip(exe.names, exe.sy, strict=True):
            if value and section and not visibility:
                check(name not in result, ('duplicate definition', name))
                result[name] = value
        return result

    old, new = definitions(before), definitions(after)
    removed = Counter()
    if model_flags:
        key = stage['model_find'].encode()
        check(key in old and key not in after.names, 'missing model transition')
        removed[key, 0x22, 0, True, 1] = 1
        del old[key]
    check(symbols(before) == symbols(after) + removed, 'changed desktop ABI')
    check(old.keys() == new.keys(), 'different definition inventory')
    return old, new


def rebase(data, source, old, new, mapping, counts):
    # Reconstruct from the reference image alone. The call decoder checks
    # register operands and old targets before the new targets are encoded.
    image = Elf(data)
    plain, _ = calls['restore'](image, old)
    result = bytearray(calls['bind'](Elf(plain), new))
    for at, _, target in calls['slots'](image, old):
        if target and data[at:at+8] != result[at:at+8]:
            counts['calls'] += 1
    # Numeric matches alone are unsafe. A literal SVG colour, for example,
    # can coincide with a function address. Only replace words described
    # by a named input relocation which disappeared during binding.
    pending = core['write_slots'](image)
    before, after = mapping
    for va, info, delta in struct.iter_unpack('>III', source.bytes('.rela.dyn')):
        if va in pending:
            continue
        symbol, kind = info >> 8, info & 255
        name = source.names[symbol]
        check(name in before and kind in (3, 20), ('unknown binding', name, kind))
        check(delta == 0 or (delta == 8 and name.startswith(b'_ZTV')), ('unexpected offset', name))
        sections = ('.got',) if kind == 20 else ('.data.rel.ro', '.data')
        section, = [s for s in sections if image.sec[s][3] <= va <= image.sec[s][3]+image.sec[s][5]-4]
        base, pos, size = image.sec[section][3:6]
        check(va % 4 == 0 and source.sec[section][3:6] == (base, pos, size),
              ('invalid location', section, name))
        off = pos+va-base
        check(image.word(off) == before[name]+delta, ('wrong original address', name))
        if before[name] != after[name]:
            struct.pack_into('>I', result, off, after[name]+delta)
            counts[section] += 1
    return bytes(result)


def cohort(log):
    rows = [line.split() for line in log.read_text().splitlines() if ' class slots ' in line]
    slots = {r[0]: int(r[3]) for r in rows}
    check(main in slots and len(slots) == len(rows) and all(v > 0 for v in slots.values()),
          'missing or duplicate class slots')
    del slots[main]
    return slots


def compare(before, before_log, after, after_log, plain, placed, *, model_flags=False):
    targets = [calls['inventory'](program)[1] for program in (before, after)]
    check(targets[0].keys() == targets[1].keys(), 'changed client resolution')
    mapping = addresses(*(stage['Executable']((p/main).read_bytes()) for p in (before, after)), model_flags=model_flags)
    clients = cohort(before_log)
    check(clients == cohort(after_log) and set(stage['apps']) <= clients.keys(), 'changed clients')
    def files(program):
        return {p.name for p in program.iterdir() if p.is_file() and '.so' in p.name}
    names = files(before)
    check(names == files(after) and clients.keys() <= names, 'changed library inventory')
    counts = Counter()
    for name in sorted(names):
        reference = (before/name).read_bytes()
        if name in clients:
            # The editor libraries have a first binding pass before the
            # plain stage. Other clients still carry all their data relocations.
            source = Elf(((placed if name in stage['apps'] else plain)/name).read_bytes())
            reference = rebase(reference, source, *targets, mapping, counts)
        check(reference == (after/name).read_bytes(), ('unexpected changes', name))
    print(len(clients), 'bound clients,', len(names)-len(clients), 'unchanged libraries', dict(counts))


if __name__ == '__main__':
    model_flags = sys.argv[1:2] == ['--model-flags']
    paths = sys.argv[2:] if model_flags else sys.argv[1:]
    if len(paths) != 6:
        sys.exit('usage: check-desktop-transition251.py [--model-flags] OLD_PROGRAM OLD_STAGE_LOG NEW_PROGRAM NEW_STAGE_LOG PLAIN_PROGRAM ENGINE_PLACED')
    compare(*map(Path, paths), model_flags=model_flags)
