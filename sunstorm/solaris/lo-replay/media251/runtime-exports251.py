"""Narrow the bundled C++ runtime to this closed Solaris application tree."""
from pathlib import Path
import re
import runpy
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'lookup-layout251.py'))
Image = runpy.run_path(str(here/'check-program251.py'))['Image']
Elf, check = ops['Elf'], ops['check']
runtime = Path('libreoffice/program/libstdc++.so.6')


def private(tree):
    elf = Elf((tree/runtime).read_bytes())
    # Preserve RTTI, data, allocator replacements, ABI hooks, thunks and
    # interposable duplicates. Restrict to standard library functions.
    names = {name.decode() for name, sym in zip(elf.names, elf.sy)
             if sym[3] in (18, 34) and sym[4] == 0 and sym[5] and
             re.fullmatch(rb'_Z(?:N[KVR]*St|St|N[KVR]*S[biosd])[A-Za-z0-9_]+', name)}
    for path in tree.rglob('*'):
        if path == tree/runtime or not path.is_file():
            continue
        data = path.read_bytes()
        if data.startswith(b'\x7fELF'):
            image = Image(path)
            names.difference_update(image.defs, image.refs, image.weak_refs)
        # Include literal names passed to dynamic lookup by bundled code.
        names.difference_update(s.decode() for s in re.findall(rb'_Z[A-Za-z0-9_]+', data))
    check(names, 'empty private runtime list')
    return names


def script(names):
    return '{ local:\n' + ''.join('  '+n+';\n' for n in sorted(names)) + '};\n'


def stage(tree, folder):
    target = tree/runtime
    candidate = folder/runtime.name
    names = private(tree)
    check(script(names) == (folder/'runtime.map').read_text(), 'stale runtime export map')
    old, new = Image(target), Image(candidate)
    check(old.defs - names == new.defs and names <= old.defs and
          old.needed == new.needed and new.refs <= old.refs and
          new.weak_refs <= old.weak_refs and '__wrap__Unwind_Resume' in new.defs,
          'unexpected private runtime interface')
    stream = []
    for name in (ops['core'], *ops['apps']):
        stream.extend(ops['requests'](Elf((target.parent/name).read_bytes())))
    elf = Elf(candidate.read_bytes())
    target.write_bytes(ops['arrange'](elf, stream + ops['requests'](elf)).b)
    print(len(names), 'private runtime functions')


if __name__ == '__main__':
    Path(sys.argv[2]).write_text(script(private(Path(sys.argv[1]))))
