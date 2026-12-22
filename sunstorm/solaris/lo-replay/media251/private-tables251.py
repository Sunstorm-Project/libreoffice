"""Plan local bindings for unique support objects in the closed SPARC image.

Keep _ZTI identity and exception matching external, even when its name
storage and virtual tables can be resolved inside one library.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import runpy
import sys
import struct
import tempfile

types = runpy.run_path(str(Path(__file__).with_name('private-types251.py')))
pattern = re.compile(rb'_ZT[SVT][A-Za-z0-9_]+')


def inventory(root, plan, controls=None):
    targets = {root/'libreoffice/program'/name for name in types['libraries']}
    candidates = {}
    owners = Counter()
    literals = set()
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise ValueError('require unpacked real files: '+str(path))
        if not path.is_file():
            continue
        # Examine the four pre-localization links in the context of the
        # actual clients. The staged copies already have hidden tables.
        source = controls/path.name if controls and path in targets else path
        if source.is_symlink() or not source.is_file():
            raise ValueError('missing or indirect visibility control '+str(source))
        data = source.read_bytes()
        if data.startswith(b'\x7fELF'):
            if data[:6] != b'\x7fELF\x01\x02' or data[18:20] != b'\0\x02':
                raise ValueError(path)
            entries = list(types['symbols'](source))
            owners.update(name for name, *_ in entries)
            if path in targets:
                candidates[path] = [name for name, info, vis, idx in entries
                                    if info == 33 and not vis and 0 < idx < 0xff00
                                    and pattern.fullmatch(name.encode())]
                # Ignore the definition's own spelling only in .dynstr.
                # A literal elsewhere may be passed to dlsym.
                base, = struct.unpack_from('>I', data, 32)
                stride, count = struct.unpack_from('>HH', data, 46)
                rows = [struct.unpack_from('>10I', data, base+i*stride) for i in range(count)]
                dynsym, = [row for row in rows if row[1] == 11]
                strings = rows[dynsym[6]]
                start, size = strings[4:6]
                if strings[1] != 3 or start+size > len(data):
                    raise ValueError(path)
                data = data[:start]+b'\0'+data[start+size:]
        literals.update(match.decode() for match in pattern.findall(data))
    if candidates.keys() != targets:
        raise ValueError('missing engine')
    plan.mkdir()
    for path in sorted(targets):
        names = sorted(n for n in candidates[path] if owners[n] == 1 and n not in literals)
        if not names:
            raise ValueError(path)
        (plan/(path.name+'.names')).write_text(''.join(n+'\n' for n in names))
        (plan/(path.name+'.sha')).write_text(sha256((controls/path.name if controls else path).read_bytes()).hexdigest()+'\n')
        print(path.name, len(names), sum(len(n)+1 for n in names))


def validate(tree, control, candidate, image, *, placed=False):
    """Check both the visibility change and the installed engine interfaces."""
    elf = runpy.run_path(str(Path(__file__).with_name('symbol-layout251.py')))['Elf']

    def interface(path):
        obj = elf(path.read_bytes())
        return Counter((name, info, vis, bool(idx), size if info & 15 == 1 else 0)
                       for name, (_, _, size, info, vis, idx) in zip(obj.names, obj.sy)
                       if name and info >> 4)

    with tempfile.TemporaryDirectory() as tmp:
        plan = Path(tmp)/'plan'
        inventory(tree, plan, control if placed else None)
        for name in types['libraries']:
            old, new = control/name, candidate/name
            staged = tree/'libreoffice/program'/name
            hidden = set((plan/(name+'.names')).read_bytes().splitlines())
            before, after = interface(old), interface(new)
            removed = before-after
            expected = after if placed else before
            if (expected != interface(staged) or after-before or
                    image(old).needed != image(new).needed or
                    {k[0] for k in removed} != hidden or
                    any(k[1:4] != (33, 0, True) or v != 1 for k, v in removed.items())):
                raise ValueError(('unexpected table relink', name))


if __name__ == '__main__':
    root, plan = map(Path, sys.argv[1:])
    inventory(root, plan)
