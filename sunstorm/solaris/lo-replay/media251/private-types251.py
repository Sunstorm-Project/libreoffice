"""Inventory module-local type families or weak functions and verify a closed-package relink."""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import re
import runpy
import struct

here = Path(__file__).resolve().parent
symbols = runpy.run_path(str(here/'private-data251.py'))['symbols']
contract = runpy.run_path(str(here/'module-private251.py'))['contract']
libraries = ('libsofficeapp.so', 'libswlo.so', 'libsclo.so', 'libsdlo.so')
family = ('_ZTI', '_ZTS', '_ZTV', '_ZTT')


def inventory(root, plan, weak_functions=False):
    program = root/'libreoffice/program'
    targets = {program/name for name in libraries}
    if not all(f.is_file() for f in targets):
        raise ValueError('incomplete suite')
    owners = Counter()
    for path in root.rglob('*'):
        if path.is_symlink() and not path.exists():
            raise ValueError(path)
        if path.is_dir() and path.is_symlink():
            raise ValueError('inventory requires real package directories: '+str(path))
        if path.is_file():
            with path.open('rb') as stream:
                header = stream.read(52)
            if header.startswith(b'\x7fELF'):
                if (len(header) != 52 or header[:6] != b'\x7fELF\x01\x02'
                        or struct.unpack_from('>H', header, 18)[0] != 2):
                    raise ValueError('expected SPARC ELF32 input: '+str(path))
            if weak_functions:
                # Any other definition or import, including weak imports, disqualifies it.
                owners.update({n for n, *_ in symbols(path)})
                continue
            owners.update({n[4:] for n, *_ in symbols(path) if n.startswith(family)})
    plan.mkdir()
    for path in sorted(targets):
        names = []
        for name, info, visibility, index in symbols(path):
            if weak_functions:
                if (info == 34 and visibility == 0 and 0 < index < 0xff00
                        and owners[name] == 1 and re.fullmatch('_Z[a-zA-Z0-9_]+', name)):
                    names.append(name)
                continue
            if (info == 33 and visibility == 0 and index and name.startswith(family)
                    and owners[name[4:]] == 1 and re.fullmatch('_ZT[ISVT][a-zA-Z0-9_]+', name)):
                names.append(name)
        if not names or len(names) != len(set(names)):
            raise ValueError(path.name)
        (plan/(path.name+'.names')).write_text(''.join(n+'\n' for n in sorted(names)))
        (plan/(path.name+'.sha')).write_text(hashlib.sha256(path.read_bytes()).hexdigest()+'\n')
        print(path.name, len(names), sum(len(n)+1 for n in names))


def maps(plan, reference, output, weak_functions=False):
    pattern = '_Z[a-zA-Z0-9_]+' if weak_functions else '_ZT[ISVT][a-zA-Z0-9_]+'
    output.mkdir()
    for name in libraries:
        template = (reference/(name+'.map')).read_text()
        names = (plan/(name+'.names')).read_text().splitlines()
        if (template.count('{ local:') != 1 or not names or names != sorted(set(names))
                or not all(re.fullmatch(pattern, n) for n in names)):
            raise ValueError(name)
        body = ''.join('  '+n+';\n' for n in names)
        (output/(name+'.map')).write_text(template.replace('{ local:', '{ local:\n'+body))


def verify(plan, base, candidate, weak_functions=False):
    kind = 'FUNC' if weak_functions else 'OBJECT'
    for name in libraries:
        old, new = base/name, candidate/name
        if hashlib.sha256(old.read_bytes()).hexdigest() != (plan/(name+'.sha')).read_text().strip():
            raise ValueError('unmatched control '+name)
        deps, before = contract(old)
        after_deps, after = contract(new)
        hidden = set((plan/(name+'.names')).read_text().splitlines())
        removed = Counter({k:v for k,v in before.items() if k[0] in hidden})
        if ({k[0] for k in removed} != hidden or
                any(k[1:5] != (kind,'WEAK','DEFAULT',False) for k in removed)
                or deps != after_deps or before-removed != after):
            raise ValueError((name, (before-removed-after).most_common(3), (after-before).most_common(3)))
        print(name, len(hidden), old.stat().st_size, new.stat().st_size)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest='mode', required=True)
    build = commands.add_parser('inventory')
    build.add_argument('root', type=Path)
    build.add_argument('plan', type=Path)
    scripts = commands.add_parser('maps')
    scripts.add_argument('plan', type=Path)
    scripts.add_argument('reference', type=Path)
    scripts.add_argument('output', type=Path)
    check = commands.add_parser('verify')
    check.add_argument('plan', type=Path)
    check.add_argument('base', type=Path)
    check.add_argument('candidate', type=Path)
    for command in (build, scripts, check):
        command.add_argument('--weak-functions', action='store_true')
    args = parser.parse_args()
    if args.mode == 'inventory':
        inventory(args.root, args.plan, args.weak_functions)
    elif args.mode == 'maps':
        maps(args.plan, args.reference, args.output, args.weak_functions)
    else:
        verify(args.plan, args.base, args.candidate, args.weak_functions)
