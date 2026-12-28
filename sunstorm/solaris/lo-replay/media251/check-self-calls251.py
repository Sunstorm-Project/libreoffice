# SPDX-License-Identifier: MPL-2.0
"""Independently disassemble the SS2 private same-object PLT edits on the host."""
from pathlib import Path
import runpy
import struct
import sys

from capstone import Cs, CS_ARCH_SPARC, CS_MODE_BIG_ENDIAN

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'self-calls251.py'))
Elf, check = ops['Elf'],ops['check']
decode = Cs(CS_ARCH_SPARC,CS_MODE_BIG_ENDIAN)
decode.detail = True


def reject(name, before, after, private, offset=None):
    data = bytearray(after.b)
    if offset is not None:
        data[offset] ^= 1
    try:
        ops['verify'](name,before,Elf(bytes(data)),private)
    except ValueError:
        return
    raise ValueError(('accepted corrupt call plan',name,offset))


def inspect(name, before, after, private):
    ph = before.sec['.plt']
    code = before.sec['.text']
    records = struct.iter_unpack('>III',before.bytes('.rela.plt'))
    edits = {}
    restored = bytearray(after.b)
    for va,info,addend in records:
        pos = ph[4]+va-ph[3]
        old, new = (x.b[pos:pos+12] for x in (before,after))
        if old==new:
            continue
        i = info>>8
        key = before.names[i]
        _,target,length,kind,visibility,section = before.sy[i]
        check(key in private and i not in before.now and i not in edits and
              info&255==21 and not addend and kind==18 and not visibility and
              list(before.sec)[section]=='.text' and length and
              code[3]<=target<target+length<=code[3]+code[5], ('symbol',name,key))
        for bias in (0,0x63000000):
            for chunk,dest in ((old,ph[3]),(new,target)):
                ins = list(decode.disasm(chunk,va+bias))
                check([op.mnemonic for op in ins]==['sethi','ba,a','nop'] and
                      ins[0].operands[0].imm==va-ph[3] and
                      ins[0].reg_name(ins[0].operands[1].reg)=='g1' and
                      ins[1].operands[0].imm==dest+bias, ('disassembly',name,key,bias))
        restored[pos+4:pos+8] = old[4:8]
        edits[i] = pos
    check(edits and bytes(restored)==before.b,('residual edit',name))
    i,pos = next(iter(edits.items()))
    for offset in (pos,pos+4,pos+7,pos+11,code[4]):
        reject(name,before,after,private,offset)
    reject(name,before,after,private-{before.names[i]})
    return len(edits)


def compare(tree,sdk,installed=None):
    images,private = ops['inventory'](tree,sdk)
    total = 0
    for name,data in ops['prepare'](tree,sdk):
        expected = Elf(data)
        if installed is not None:
            # Later address passes may change other sections. Require
            # identical PLT instructions, call names and destinations.
            actual = Elf((installed/'libreoffice/program'/name).read_bytes())
            for section in ('.plt','.text'):
                check(expected.sec[section][3]==actual.sec[section][3] and
                      expected.bytes(section)==actual.bytes(section), ('installed code',name,section))
            def endpoints(image):
                for va,info,add in struct.iter_unpack('>III',image.bytes('.rela.plt')):
                    i = info>>8
                    yield (va,info&255,add,image.names[i],image.sy[i][1:],
                           ops['stage']['version'](image,i))
            check(list(endpoints(expected))==list(endpoints(actual)), ('installed call records',name))
        total += inspect(name,images[name],expected,private)
    print(total,'verified relative branches in',len(images),'libraries at two load biases')


if __name__=='__main__':
    compare(Path(sys.argv[1]),list(map(Path,sys.argv[2:])))
