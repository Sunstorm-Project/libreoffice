"""Experimental SS2 link pass. Only run on private, freshly staged images."""
from pathlib import Path
import runpy
import struct

ops = runpy.run_path(str(Path(__file__).with_name('reloc-order251.py')))
check, Elf = ops['check'], ops['Elf']
magic = 0x53535431
repeat_magic = 0x53535432
relative_count = 0x6ffffff9


def runs(addresses):
    cursor = addresses[0]
    result = []
    for address in addresses:
        check(address >= cursor and address % 4 == 0, 'unordered or unaligned target')
        skip = (address-cursor)//4
        if not skip and result and result[-1] & 65535 != 65535:
            result[-1] += 1
        else:
            while skip > 65535:
                result.append(65535 << 16)
                skip -= 65535
            result.append(skip << 16 | 1)
        cursor = address + 4
    return result


def targets(elf):
    count, _ = ops['groups'](elf)
    section = elf.sec['.data.rel.ro']
    base, offset, size = section[3:6]
    phoff = elf.word(28)
    stride, number = elf.unpack('HH', 42)
    check(stride == 32, 'program header size')
    ph = [elf.unpack('8I', phoff+i*stride) for i in range(number)]
    check(not any(h[0] == 0x6474e552 for h in ph), 'loader-enforced RELRO')
    check(any(t == 1 and flags & 2 and va <= base and base+size <= va+span
              and base-va == offset-pos for t,pos,va,_,span,_,flags,_ in ph),
          'not writable file data')
    exported = set()
    for _, addr, length, info, other, idx in elf.sy:
        if idx and info >> 4 and (other & 3) not in (1, 2) and base <= addr < base+size:
            check(length and addr+length <= base+size, 'unbounded data export')
            exported.update(range(addr & ~3, addr+length, 4))
    local = {}
    kept = bytearray()
    prefix = elf.bytes('.rela.dyn')[:12*count]
    for addr, info, addend in struct.iter_unpack('>III', prefix):
        if base <= addr and addr+4 <= base+size and addr not in exported:
            check(not elf.word(offset+addr-base), 'nonzero addend slot')
            local[addr] = addend
        else:
            kept.extend(struct.pack('>III', addr, info, addend))
    check(local and kept, 'missing local or retained targets')
    tail = elf.bytes('.rela.dyn')[12*count:]
    tag = elf.word(elf.sec['.sstrel'][4])
    check(tag in (magic, repeat_magic), 'unknown initializer')
    if tag == magic:
        return local, kept+tail, len(local)
    # R_SPARC_32 produces S+A regardless of the target address. Leave
    # one original loader relocation per symbol/addend per 64 KiB region.
    # Never borrow from exported objects or chain through another copy.
    check(max(local.values()) < 0x80000000, 'reserved addend bit')
    relative = len(local)
    seeds = {}
    for addr, info, addend in struct.iter_unpack('>III', tail):
        if (info & 255 == 3 and base <= addr and addr+4 <= base+size
                and addr not in exported and not elf.word(offset+addr-base)):
            key = info, addend, (addr-base) >> 16
            seeds[key] = min(seeds.get(key, addr), addr)
    for addr, info, addend in struct.iter_unpack('>III', tail):
        seed = seeds.get((info, addend, (addr-base) >> 16))
        if (seed is not None and addr > seed and addr+4 <= base+size
                and addr not in exported and not elf.word(offset+addr-base)):
            local[addr] = 0x80000000 | (addr-seed)
        else:
            kept.extend(struct.pack('>III', addr, info, addend))
    check(len(local) > relative, 'no repeated references')
    return local, kept, relative


def pack(elf):
    hdr = elf.sec['.sstrel']
    tag = elf.word(hdr[4])
    check(hdr[2] == 2 and hdr[3] == hdr[4] and
          elf.bytes('.sstrel') == struct.pack('>5I', tag, 0, 0, 0, 0), 'wrong initializer')
    init = elf.unpack('9I', elf.sec['.init'][4])
    check(elf.sec['.init'][5] == 36 and init[0] == 0x9de3bfa0 and
          init[1] >> 30 == 1 and init[2] == 0x01000000, 'unexpected startup code')
    local, kept, relative = targets(elf)
    addresses = sorted(local)
    words = runs(addresses)
    data = bytearray(elf.b)
    rela = elf.sec['.rela.dyn']
    start = rela[4]
    removed = 12*len(addresses)
    table = start + removed - 4*len(words)
    check(table > start, 'no savings')
    data[start:table] = bytes(table-start)
    struct.pack_into('>'+str(len(words))+'I', data, table, *words)
    data[start+removed:start+removed+len(kept)] = kept
    struct.pack_into('>5I', data, hdr[4], tag, hdr[3], table, len(words), addresses[0])
    base, offset, _ = elf.sec['.data.rel.ro'][3:6]
    for addr, addend in local.items():
        struct.pack_into('>I', data, offset+addr-base, addend)
    # Keep the end of RELA and the entire PLT fixed. Loader still handles
    # every symbol lookup, including the initializer's own GOT entries.
    changes = {7: removed, 8: -removed, relative_count: -relative}
    for i, (tag, value) in enumerate(struct.iter_unpack('>II', elf.bytes('.dynamic'))):
        if tag in changes:
            struct.pack_into('>I', data, elf.sec['.dynamic'][4]+8*i+4, value+changes.pop(tag))
    check(not changes, 'missing dynamic tag')
    index, = [i for i in range(elf.unpack('H', 48)[0])
              if elf.unpack('10I', elf.word(32)+40*i) == rela]
    struct.pack_into('>III', data, elf.word(32)+40*index+12,
                     start+removed, start+removed, rela[5]-removed)
    return bytes(data)


def verify(old, new):
    before, _ = ops['groups'](old)
    after, _ = ops['groups'](new)
    local, kept, relative = targets(old)
    delta = len(local)*12
    adjustments = {7: delta, 8: -delta, relative_count: -relative}
    expected = [(t, v+adjustments.get(t, 0)) for t,v in
                struct.iter_unpack('>II', old.bytes('.dynamic'))]
    check(expected == list(struct.iter_unpack('>II', new.bytes('.dynamic'))),
          'unexpected dynamic tags')
    check(old.sec.keys() == new.sec.keys(), 'section inventory')
    check(old.b[:52] == new.b[:52], 'ELF header changed')
    begin = old.word(28)
    end = begin+32*old.unpack('H', 44)[0]
    check(old.b[begin:end] == new.b[begin:end], 'segment headers changed')
    check(after == before-relative and
          new.bytes('.rela.dyn') == kept and
          new.bytes('.rela.plt') == old.bytes('.rela.plt'), 'loader records changed')
    tag, self_addr, table, count, cursor = new.unpack('5I', new.sec['.sstrel'][4])
    check(tag == old.word(old.sec['.sstrel'][4]) and self_addr == new.sec['.sstrel'][3] and
          old.sec['.rela.dyn'][4] <= table and table+4*count == new.sec['.rela.dyn'][4],
          'invalid table')
    data = bytearray(old.bytes('.data.rel.ro'))
    base = old.sec['.data.rel.ro'][3]
    for i in range(count):
        run = new.word(table+4*i)
        cursor += 4*(run >> 16)
        for _ in range(run & 65535):
            check(cursor in local, 'unexpected run address')
            struct.pack_into('>I', data, cursor-base, local.pop(cursor))
            cursor += 4
    check(not local and data == new.bytes('.data.rel.ro'), 'incorrect addends')
    for name in old.sec.keys() - {'.rela.dyn', '.data.rel.ro', '.sstrel', '.dynamic'}:
        check(old.sec[name] == new.sec[name] and (old.sec[name][1] == 8 or old.bytes(name) == new.bytes(name)), name)
    return delta//12, count, table-old.sec['.rela.dyn'][4]


def stage(program, names):
    for name in names:
        path = program/name
        old = ops['read_image'](program, name)
        data = pack(old)
        moved, count, saved = verify(old, Elf(data))
        path.write_bytes(data)
        print(name, moved, 'relocations in', count, 'runs,', saved, 'bytes skipped')
