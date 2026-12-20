"""Check staged private definition indexes against the module-probe control."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
test = runpy.run_path(str(here/'check-definition-index251.py'))
idx, Elf, check = test['mod'], test['Elf'], test['check']
program = Path('libreoffice/program')
sources = {'libsofficeapp.so', 'libvclplug_genlo.so', 'libicui18n.so.78', 'libcairo-lo.so.2'}


def compare(old, new):
    a, b = map(test['manifest'], (old, new))
    changed = {program/n for n in sources}
    removed = 0
    for path in idx['components'](old/'tree'/program):
        before = Elf(path.read_bytes())
        after = Elf((new/'tree'/program/path.name).read_bytes())
        idx['verify'](before, after)
        expected, count = idx['generate'](before)
        check(expected.b == after.b, path.name)
        if count:
            changed.add(program/path.name)
            removed += count
            test['corrupt'](before, after)
            check(idx['generate'](after)[0].b == after.b, 'non-idempotent index')
    check(a.keys() == b.keys() and {Path(k) for k in a if a[k] != b[k]} == changed,
          'unexpected changed files')
    for name in sources:
        before, after = (Elf((root/'tree'/program/name).read_bytes()) for root in (old,new))
        check(before.names == after.names and before.pinned() == after.pinned(), name)
        raw = bytearray(after.b)
        off, size = before.ss[4:6]
        raw[off:off+size] = before.t
        for i in range(len(before.sy)):
            off = before.ds[4]+16*i
            raw[off:off+4] = before.b[off:off+4]
        check(bytes(raw) == before.b, name)
    print(len(changed)-len(sources), 'indexes,', removed, 'imports,', len(sources), 'name tables')


if __name__ == '__main__':
    compare(*map(Path, sys.argv[1:]))
