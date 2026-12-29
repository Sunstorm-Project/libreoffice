# SPDX-License-Identifier: MPL-2.0
"""Check that a new SS2 executable only retargeted the same panel references."""
from collections import Counter, defaultdict
from pathlib import Path
import runpy
import sys

stage = runpy.run_path(str(Path(__file__).with_name('resident-stage251.py')))
check = stage['check']


def definitions(program):
    exe = stage['Executable']((program/'soffice.bin').read_bytes())
    result = defaultdict(set)
    for i, (_, address, size, info, other, section) in enumerate(exe.sy):
        if not address or not section or not exe.names[i]:
            continue
        name = exe.names[i]
        key = name, info, other, stage['version'](exe,i)
        result[address].add((key,0))
        if name.startswith(b'_ZTV') and size >= 12:
            result[address+8].add((key,8))
    return result


def target(image, pos):
    # SPARC sethi %hi(addr),%g1 followed by jmpl %g1+%lo(addr),%g0.
    hi, lo = image.word(pos), image.word(pos+4)
    check(hi & 0xffc00000 == 0x03000000 and lo & 0xfffffc00 == 0x81c06000,
          ('unexpected panel PLT entry',pos))
    return ((hi & 0x3fffff)<<10) | (lo & 1023)


def compare(before, after):
    programs = [p/'tree/libreoffice/program' for p in (before,after)]
    left, right = map(definitions,programs)
    x, y = [stage['Elf']((p/'libvclplug_genlo.so').read_bytes()) for p in programs]
    check(len(x.b)==len(y.b) and x.sec==y.sec,'panel layout changed')
    rebuilt = bytearray(x.b)
    counts = Counter()
    for section in ('.got','.data','.data.rel.ro','.plt'):
        start, size = x.sec[section][4:6]
        # Each 12-byte PLT entry keeps its first word. Compare the
        # instruction pair together even when only the low bits move.
        slots = range(start+4,start+size-7,12) if section=='.plt' else range(start,start+size,4)
        width = 8 if section=='.plt' else 4
        for pos in slots:
            if rebuilt[pos:pos+width]==y.b[pos:pos+width]:
                continue
            if section=='.plt':
                old,new = target(x,pos),target(y,pos)
            else:
                old,new = x.word(pos),y.word(pos)
            check(left.get(old,set()) & right.get(new,set()),
                  ('different executable target',section,pos,old,new))
            rebuilt[pos:pos+width] = y.b[pos:pos+width]
            counts[section] += 1
    check(rebuilt==y.b,'panel changed outside executable references')
    return counts


if __name__=='__main__':
    print(compare(*map(Path,sys.argv[1:])))
