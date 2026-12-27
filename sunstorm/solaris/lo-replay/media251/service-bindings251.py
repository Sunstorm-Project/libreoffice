# SPDX-License-Identifier: MPL-2.0
"""Prebind only services already requiring the fixed SPARC desktop at load time."""
from collections import Counter
from pathlib import Path
import runpy

here = Path(__file__).resolve().parent
audit = runpy.run_path(str(here/'check-desktop-addresses251.py'))
addr = audit['ops']
calls, stage, check, Elf = (addr[k] for k in ('calls', 'stage', 'check', 'Elf'))
main = stage['main']
image = stage['Image']


def utilities(tree, program, *, include_refs=False, executable_only=()):
    # Include the alternate SAL path and every standalone tool. Do not use
    # the editor's addresses in a library required by another executable.
    skip, definitions = set(), set()
    todo = []
    for path in tree.rglob('*'):
        if not path.is_file() or path == program/main:
            continue
        with path.open('rb') as f:
            header = f.read(18)
        if header[:4] != b'\x7fELF':
            continue
        check(header[4:6] == b'\1\2' and header[16:] in (b'\0\2', b'\0\3'), path)
        if header[17] == 2 or path.parent != program:
            obj = image(path)
            symbols = obj.defs | obj.refs | obj.weak_refs if include_refs else obj.defs
            # ET_EXEC exports cannot interpose in soffice.bin. A caller
            # may distinguish private storage in separate executables
            # from definitions in loadable objects. Always walk every
            # tool's dependencies, even for those definitions.
            for symbol in (n.encode('ascii') for n in symbols):
                if header[17] != 2 or symbol not in executable_only:
                    definitions.add(symbol)
            todo.extend(obj.needed)
    while todo:
        name = todo.pop()
        check(Path(name).name == name, name)
        if name not in skip and (program/name).is_file():
            skip.add(name)
            todo.extend(image(program/name).needed)
    return skip, definitions


def plan(tree, sdk):
    program = tree/'libreoffice/program'
    skip, external = utilities(tree, program)
    excluded = addr['scope'](tree, sdk) | external
    clients, _ = calls['inventory'](program)
    skip.update(clients)
    exe = addr['Executable']((program/main).read_bytes())
    targets = addr['definitions'](exe, excluded)
    funcs = {k:v for k,(v,t) in targets.items() if t == 2}
    # This pass runs after the existing 12 editor clients. Keep the symbol
    # and lookup tables intact, including the full eager PLT binding path.
    for path in sorted(program.glob('lib*.so*')):
        if not path.is_file() or path.name in skip:
            continue
        obj = image(path)
        if not any(key.encode('ascii') in targets for key in obj.refs):
            continue
        before = stage['rel']['read_image'](program, path.name)
        if '.rela.dyn' not in before.sec:
            continue
        rows = list(addr['slots'](before, targets))
        if not rows:
            continue
        # All of these imports are strong, unversioned, zero-addend and
        # non-PLT. Leave one entire name to ld.so.1 so absence of the
        # required executable continues to fail before any constructor.
        counts = Counter(row[3] for row in rows)
        keep = min(counts, key=counts.get)
        yield path.name, before, exe, excluded, targets, funcs, keep, rows


def check_import(linked, targets, keep, rows):
    required = [r for r in rows if r[3] == keep]
    check(required and list(addr['slots'](linked, targets)) == required,
          'service no longer requires desktop')


def bind(before, exe, excluded, targets, funcs, keep, rows):
    after = before
    fixed = [r for r in rows if r[3] != keep]
    if fixed:
        subset = targets.copy()
        del subset[keep]
        after, placed = addr['place'](before, subset)
        check(placed == fixed, 'wrong service address set')
        writes, _, _ = audit['verify'](before, after, exe, excluded | {keep})
        check(writes == len(fixed), 'service write count')
    data = calls['bind'](after, funcs)
    linked = Elf(data)
    restored, count = calls['restore'](linked, funcs)
    check(restored == after.b, 'unrelated service changes')
    check_import(linked, targets, keep, rows)
    return data, count, len(fixed)


def prepare(tree, sdk):
    totals = Counter()
    for name, before, *settings in plan(tree, sdk):
        data, count, writes = bind(before, *settings)
        if not count and not writes:
            continue
        totals.update(clients=1, calls=count, writes=writes)
        print(name, 'service calls', count, 'addresses', writes)
        yield name, data
    check(totals['clients'] and totals['calls'] and totals['writes'], 'no service bindings')
    print('service bindings', dict(totals))
