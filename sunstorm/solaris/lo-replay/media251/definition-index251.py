"""Optional SPARC SysV export lookup index for isolated suite images."""
from pathlib import Path
import runpy
import struct

ops = runpy.run_path(str(Path(__file__).with_name('lookup-layout251.py')))
Elf, check = ops['Elf'], ops['check']


def import_only(sym):
    # Zero value and size, default-visible STB_GLOBAL, STT_OBJECT or STT_FUNC,
    # SHN_UNDEF. Preserve weak, nonzero PLT, special and versioned definitions.
    return sym[1:] in ((0, 0, 17, 0, 0), (0, 0, 18, 0, 0))


def index(elf):
    section = elf.sec['.hash']
    off = section[4]
    nb, ns = elf.unpack('II', off)
    check(nb and ns == len(elf.sy) and section[5] == 4*(2+nb+ns), 'hash dimensions')
    check('.gnu.hash' not in elf.sec and section[1] == 5, 'unexpected hash type')
    check([v for t,v in struct.iter_unpack('>II',elf.bytes('.dynamic')) if t==4]
          == [section[3]], 'DT_HASH mismatch')
    chains = dict(elf.chains())
    for key, chain in chains.items():
        for i in chain:
            check(ops['bucket'](elf.names[i],nb)==key, 'misplaced symbol')
    return off, nb, chains


def verify(before, after):
    off, nb, chains = index(before)
    stop = off + before.sec['.hash'][5]
    check(before.b[:off+8]==after.b[:off+8] and before.b[stop:]==after.b[stop:],
          'non-index change')
    _, _, result = index(after)
    expected = {}
    for key, chain in chains.items():
        kept = [i for i in chain if not import_only(before.sy[i])]
        if kept:
            expected[key] = kept
    check(expected == result, 'lookup order or coverage changed')
    # No stale links from imports or reserved entries.
    seen = {i for chain in result.values() for i in chain}
    for i in range(len(after.sy)):
        if i not in seen:
            check(after.word(off+8+4*(nb+i))==0, 'unreachable chain link')


def generate(elf):
    off, nb, chains = index(elf)
    data = bytearray(elf.b)
    removed = 0
    for key, chain in chains.items():
        tail = key
        for i in chain:
            if import_only(elf.sy[i]):
                struct.pack_into('>I',data,off+8+4*(nb+i),0)
                removed += 1
                continue
            struct.pack_into('>I',data,off+8+4*tail,i)
            tail = nb+i
        struct.pack_into('>I',data,off+8+4*tail,0)
    out = type(elf)(bytes(data))
    verify(elf,out)
    return out,removed


def stage(program, modules):
    for name in modules:
        target = program/name
        check(not target.is_symlink() and target.stat().st_nlink==1, name)
        out, removed = generate(Elf(target.read_bytes()))
        check(removed>0, 'expected unmodified input')
        target.write_bytes(out.b)
        print(name,removed,'import-only entries bypassed')


def components(program):
    """Limit the extra pass to private office components and split providers."""
    excluded = {*ops['apps'], *ops['shared'], ops['core']}
    for path in sorted(program.glob('lib*.so')):
        name = path.name
        if name in excluded or not (name.endswith('lo.so') or name.startswith('libsst')):
            continue
        check(not path.is_symlink() and path.stat().st_nlink == 1, name)
        yield path


def stage_components(program):
    for path in components(program):
        before = Elf(path.read_bytes())
        after, count = generate(before)
        if count:
            path.write_bytes(after.b)
            print(path.name, count, 'component imports bypassed')
            yield path.name
        else:
            check(before.b == after.b, path.name)
