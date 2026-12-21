"""Resolve direct calls into the fixed desktop for its inseparable SPARC modules."""
from pathlib import Path
import runpy
import struct

stage = runpy.run_path(str(Path(__file__).with_name('resident-stage251.py')))
Elf, check, Image = (stage[k] for k in ('Elf', 'check', 'Image'))
nop = 0x01000000


def inventory(program):
    # Restrict this pass to modules already bound to this exact executable
    # and their reverse DT_NEEDED closure. Other tools have their own scope.
    exe = stage['Executable']((program/stage['main']).read_bytes())
    targets = stage['targets'](exe)
    needed = {}
    for path in sorted(program.glob('*.so*')):
        if not path.is_file() or path.is_symlink():
            continue
        image = Image(path)
        needed[path.name] = image.needed
        for name in image.defs:
            targets.pop(name.encode('ascii'), None)
    clients = set(stage['apps'])
    check(clients <= needed.keys(), 'missing desktop module')
    while True:
        new = {name for name, deps in needed.items() if deps & clients} - clients
        if not new:
            break
        clients.update(new)
    return sorted(clients), targets


def slots(e, targets):
    # Solaris Linkers and Libraries Guide, 32-bit SPARC PLT. The first
    # four entries belong to ld.so.1. Preserve all DT_JMPREL records and
    # the first instruction of every slot, including the next delay slot.
    h = e.sec['.plt']
    base, pos, size = h[3:6]
    rela = e.sec['.rela.plt']
    tags = list(struct.iter_unpack('>II', e.bytes('.dynamic')))
    for tag, value in ((3, base), (23, rela[3]), (2, rela[5]), (20, 7), (9, 12)):
        check([v for k, v in tags if k == tag] == [value], 'inconsistent PLT tags')
    check(h[1:3] == (1, 7) and base % 4 == pos % 4 == 0 and
          rela[1] == 4 and rela[9] == 12 and rela[5] % 12 == 0 and
          52 < size == 52 + rela[5] < 1 << 22 and e.word(pos+size-4) == nop,
          'unexpected SPARC PLT')
    headers = [e.unpack('8I', e.word(28)+32*i) for i in range(e.unpack('H',44)[0])]
    check(any(t == 1 and flags & 7 == 7 and va <= base and base+size <= va+length
              and pos-offset == base-va for t,offset,va,_,length,_,flags,_ in headers),
          'unmapped PLT')
    check(not any(base <= v < base+size for v,_,_ in
                  struct.iter_unpack('>III', e.bytes('.rela.dyn'))), 'overlapping relocation')
    for j, (addr, info, addend) in enumerate(struct.iter_unpack('>III', e.bytes('.rela.plt'))):
        offset = 48 + 12*j
        i = info >> 8
        check(addr == base+offset and info & 255 == 21 and addend == 0
              and 0 < i < len(e.sy), 'unexpected R_SPARC_JMP_SLOT')
        check(e.word(pos+offset) == 0x03000000 | offset, 'invalid PLT index')
        # Default-visible, unversioned, strong, ordinary function imports.
        target = None
        if e.sy[i][1:] == (0, 0, 18, 0, 0) and stage['version'](e,i) == 1:
            target = targets.get(e.names[i])
        yield pos+offset+4, offset, target


def unresolved(offset):
    return 0x30800000 | ((-1-offset//4) & 0x3fffff), nop


def bind(e, targets):
    data = bytearray(e.b)
    for at, offset, target in slots(e, targets):
        check(e.unpack('II', at) == unresolved(offset), 'unexpected unresolved branch')
        if target is not None:
            # sethi %hi(target),%g1 followed by jmpl %g1+%lo(target),%g0
            check(0 < target < 1 << 32 and target % 4 == 0, 'bad core function')
            struct.pack_into('>II', data, at, 0x03000000 | (target >> 10),
                             0x81c06000 | (target & 1023))
    return bytes(data)


def restore(e, targets):
    # Decode independently. Enforce the register operands, immediate
    # widths and the exact destination, then recover a bytewise control.
    data = bytearray(e.b)
    count = 0
    for at, offset, target in slots(e, targets):
        hi, jump = e.unpack('II', at)
        if target is None:
            check((hi, jump) == unresolved(offset), 'unrelated call changed')
            continue
        check(hi >> 22 == 12 and jump & 0xfffffc00 == 0x81c06000,
              'invalid SPARC call instructions')
        value = ((hi & 0x3fffff) << 10) + (jump & 1023)
        check(value == target, 'call does not match executable')
        struct.pack_into('>II', data, at, *unresolved(offset))
        count += 1
    return bytes(data), count


def prepare(program):
    clients, targets = inventory(program)
    for name in clients:
        before = stage['rel']['read_image'](program, name)
        after = bind(before, targets)
        original, count = restore(Elf(after), targets)
        check(original == before.b and count, ('review desktop client', name))
        print(name, count, 'fixed calls of', len(before.plt))
        yield name, after
