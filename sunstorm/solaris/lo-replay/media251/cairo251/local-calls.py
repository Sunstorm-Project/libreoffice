"""Check the private graphics relinks against their actual packaged callers."""
from collections import Counter
from pathlib import Path
import runpy
import struct
import sys

here = Path(__file__).resolve().parent.parent
Elf = runpy.run_path(str(here/'lookup-layout251.py'))['Elf']
audit = runpy.run_path(str(here/'check-program251.py'))
Image, require = audit['Image'], audit['require']
names = ('libfontconfig-lo.so.1.16.1', 'libpixman-1.so.0', 'libXrender.so.1', 'liblcms2.so.2')


def slots(image):
    result = {}
    for addr, info, add in struct.iter_unpack('>III', image.bytes('.rela.plt')):
        require(info & 255 == 21 and not add and addr not in result, 'unknown PLT record')
        result[addr] = image.names[info >> 8]
    return result


def verify_graphics(control, trial):
    name = control.name
    require(name == trial.name and name in ('libpixman-1.so.0', 'libcairo-lo.so.2'),
            'wrong graphics pair')
    images = [Elf(f.read_bytes()) for f in (control, trial)]
    require(images[0].bytes('.text') != images[1].bytes('.text'), 'unchanged graphics code')
    for image in images:
        tags = list(struct.iter_unpack('>II', image.bytes('.dynamic')))
        sonames = [image.t[i:image.t.index(0, i)] for t, i in tags if t == 14]
        require(sonames == [name.encode()] and not any(t in (15, 22, 29) for t, _ in tags),
                'unexpected graphics SONAME, search path or text relocations')

    def contract(image):
        return Counter((image.names[i], s[3], s[4], bool(s[5]), s[2] if s[3] & 15 == 1 else 0)
                       for i,s in enumerate(image.sy) if s[3] >> 4)

    require(contract(images[0]) == contract(images[1]), 'changed graphics symbols')
    require(Image(control).needed == Image(trial).needed, 'changed graphics dependencies')
    require(Counter(slots(images[0]).values()) == Counter(slots(images[1]).values()),
            'changed graphics PLT dependencies')


def verify_placement(original, installed):
    # Package preparation reorders lookup strings and rebuilds the hash.
    # The code locations and all symbol values must survive that step.
    left, right = (Elf(p.read_bytes()) for p in (original, installed))
    for name, header in left.sec.items():
        if header[2] & 2:
            require(right.sec[name] == header, ('graphics section changed', installed, name))
            if header[1] != 8 and name not in ('.hash', '.dynsym', '.dynstr'):
                require(left.bytes(name) == right.bytes(name),
                        ('graphics content changed', installed, name))
    require([(n, *s[1:]) for n, s in zip(left.names, left.sy)]
            == [(n, *s[1:]) for n, s in zip(right.names, right.sy)],
            ('graphics symbol changed', installed))


def compare(before, after, providers):
    old, new = (Image(p) for p in (before, after))
    for field in ('defs', 'refs', 'weak_refs', 'needed'):
        require(getattr(old, field) == getattr(new, field), (before.name, field))
    a, b = (Elf(p.read_bytes()) for p in (before, after))
    for image in (a, b):
        tags = list(struct.iter_unpack('>II', image.bytes('.dynamic')))
        sonames = [image.t[i:image.t.index(0, i)] for t, i in tags if t == 14]
        require(sonames == [before.name.encode()] and not any(t in (15, 22, 29) for t, _ in tags),
                'unexpected SONAME, search path or text relocations')
    require(a.names == b.names and [s[2:] for s in a.sy] == [s[2:] for s in b.sy],
            'symbol contract changed')
    targets = {n: s[1] for n, s in zip(b.names, b.sy) if s[3] == 18 and s[4] == 0 and s[5]}
    previous, current = slots(a), slots(b)
    local = set(previous.values()) - set(current.values())
    require(local and local <= targets.keys() and set(current.values()) <= set(previous.values()),
            'unexpected PLT changes')
    require(all(providers[n.decode()] == 1 for n in local), 'ambiguous local function')
    # Function addresses referenced through the GOT can now be relative.
    # Data and external references must stay dynamically bound.
    def dynamic(image):
        return Counter((image.names[i >> 8], i & 255, v) for _, i, v in
                       struct.iter_unpack('>III', image.bytes('.rela.dyn')) if i >> 8)
    left, right = dynamic(a), dynamic(b)
    require(not (right-left), 'additional symbol relocations')
    relative = Counter(v for _, i, v in struct.iter_unpack('>III', b.bytes('.rela.dyn')) if i == 22)
    for (name, kind, value), count in (left-right).items():
        require(kind == 20 and not value and name in targets and
                providers[name.decode()] == 1 and relative[targets[name]] >= count,
                ('unexpected local address', name))

    def destinations(image):
        base = image.sec['.text'][3]
        for i, (op,) in enumerate(struct.iter_unpack('>I', image.bytes('.text'))):
            if op >> 30 == 1:
                yield i, (base + 4*i + 4*op) & 0xffffffff

    seen = Counter()
    calls = dict(destinations(b))
    require(a.sec['.text'][5] == b.sec['.text'][5], 'text length changed')
    for index, dest in destinations(a):
        name = previous.get(dest)
        if name in local:
            require(calls.get(index) == targets[name], ('wrong direct call', name, index))
            seen[name] += 1
        elif name is not None:
            require(current.get(calls.get(index)) == name, ('wrong external call', name, index))
    require(seen.keys() == local, 'unaccounted local PLT entry')
    print(before.name, len(local), 'slots', sum(seen.values()), 'direct calls',
          len(a.b)-len(b.b), 'bytes removed')


def verify(root, program):
    providers = Counter()
    for path in program.iterdir():
        if path.is_file() and ('.so' in path.name or path.name == 'soffice.bin'):
            providers.update(Image(path).defs)
    for name in names:
        control = root/'control'/name
        require(control.read_bytes() == (program/name).read_bytes(), ('graphics control drift', name))
        compare(control, root/'local'/name, providers)


if __name__ == '__main__':
    verify(*map(Path, sys.argv[1:]))
