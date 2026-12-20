"""Cluster loader-owned table inputs before private SPARC initializer runs."""
from bisect import bisect_left, bisect_right
from collections import Counter
from pathlib import Path
import re
import runpy
import struct
import sys

here = Path(__file__).resolve().parent
layout = runpy.run_path(str(here/'mapped-order251.py'))['layout']
runs = runpy.run_path(str(here/'relative-runs251.py'))
check = runs['check']
section = '.data.rel.ro'


def targets(path):
    elf = runs['Elf'](path.read_bytes())
    local, tail, _ = runs['targets'](elf)
    base, _, size = elf.sec[section][3:6]
    loader = sorted(addr for addr, _, _ in struct.iter_unpack('>III', tail)
                    if base <= addr < base+size)
    return base, size, loader, sorted(local)


def prepare(image, link_map, original, target):
    base, size, loader, _ = targets(image)
    selectors = {}
    elf = runs['Elf'](image.read_bytes())
    exports = sorted(addr for _, addr, length, info, other, idx in elf.sy
                     if idx and info >> 4 and (other & 3) not in (1, 2)
                     and base <= addr < base+size)
    # Pack inputs with unique loader references together. An object with
    # only repeated names may be fully initialized from earlier sources.
    records = [(addr, info, addend) for addr, info, addend in
               struct.iter_unpack('>III', elf.bytes('.rela.dyn'))
               if info & 255 == 3 and base <= addr < base+size]
    symbols = sorted(addr for addr, _, _ in records)
    counts = Counter((info, addend) for _, info, addend in records)
    rare = sorted(addr for addr, info, addend in records if counts[info, addend] <= 3)
    for start, length, obj, part in layout(link_map, base, size, section):
        def contains(addresses):
            return bisect_left(addresses, start) < bisect_left(addresses, start+length)
        if not contains(loader) and not contains(symbols):
            continue
        check(re.fullmatch(r'[A-Za-z0-9_.$]+', part), part)
        key = f'  {obj}({part})'
        group = 0 if contains(exports) else 1 if contains(rare) else 2
        selectors[key] = min(selectors.get(key, group), group)
    text = original.read_text()
    check(selectors and section+' :' not in text, 'unexpected input layout')
    target.write_text(text.rstrip()+'\n'+section+' : {\n'+'\n'.join(sorted(selectors, key=selectors.get))+'\n}\n')
    print(image.name, len(selectors), 'loader selectors')


def profile(path):
    base, size, loader, local = targets(path)
    pages = {addr//4096 for addr in loader}
    private = {addr//4096 for addr in local}
    return len(pages), len(pages & private), len(pages | private), len(loader)


def canonical(image, link_map):
    elf = runs['Elf'](image.read_bytes())
    base, offset, size = elf.sec[section][3:6]
    starts, keys, contents = [], [], {}
    occurrences = Counter()
    for addr, length, obj, part in layout(link_map, base, size, section):
        key = obj, part, occurrences[obj, part]
        occurrences[obj, part] += 1
        starts.append(addr)
        keys.append(key)
        pos = offset+addr-base
        contents[key] = elf.b[pos:pos+length]

    def identify(addr):
        if not base <= addr < base+size:
            return addr
        i = bisect_right(starts, addr)-1
        delta = addr-starts[i]
        check(i >= 0 and delta < len(contents[keys[i]]), ('padding reference', addr))
        return keys[i], delta

    symbols = [(s[0], identify(s[1]), *s[2:]) for s in elf.sy]
    ends = {addr+len(contents[key]): (key, len(contents[key]))
            for addr, key in zip(starts, keys)}
    start_set = set(starts)
    records = {}
    for addr, info, value in struct.iter_unpack('>III', elf.bytes('.rela.dyn')):
        dest = identify(addr), info
        check(dest not in records, 'duplicate destination')
        # An input boundary can be either the next start or one past
        # the previous array. Require a common input and offset in both
        # links. Sfx argument arrays include such end references.
        values = set()
        if info == 22 and value in ends:
            values.add(ends[value])
        if info != 22:
            values.add(value)
        elif not values or value in start_set:
            values.add(identify(value))
        records[dest] = values
    return elf, contents, symbols, records


def verify(before, after, old_map, new_map):
    a, data, syms, rels = canonical(before, old_map)
    b, moved, updated, actual = canonical(after, new_map)
    check(a.sec == b.sec, 'section layout changed')
    for name in a.sec.keys() - {section, '.text', '.dynsym', '.rela.dyn'}:
        check(a.bytes(name) == b.bytes(name), name)
    # Only immediate operands in SPARC sethi and xor may move when
    # the linker updates offsets. Keep instruction and register fields.
    words = [struct.iter_unpack('>I', image.bytes('.text')) for image in (a, b)]
    for (x,), (y,) in zip(*words):
        if x == y:
            continue
        if x & 0xc1c00000 == 0x01000000:
            mask = 0x3fffff
        else:
            check(x & 0xc1f82000 == 0x80182000, 'unexpected instruction change')
            mask = 0x1fff
        check((x ^ y) & ~mask == 0, 'changed opcode or register')
    check(data == moved, 'input data differs')
    check(syms == updated, 'dynamic symbol mismatch')
    check(rels.keys() == actual.keys(), 'changed relocation destinations')
    for key, values in rels.items():
        check(values & actual[key], ('changed reference', key, values, actual[key]))
    print(before.name, len(data), 'table inputs and', len(rels), 'records matched')


def compare(before, after):
    a, b = profile(before), profile(after)
    print(before.name, 'loader, both, union, records', a, b)
    check(b[0] < a[0] and b[1] < a[1] and b[2] <= a[2], 'no placement improvement')


if __name__ == '__main__':
    {'prepare': prepare, 'compare': compare, 'verify': verify}[sys.argv[1]](*map(Path, sys.argv[2:]))
