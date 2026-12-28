# SPDX-License-Identifier: MPL-2.0
"""Resolve same-object calls in private SS2 libraries without a load address."""
from collections import Counter
from pathlib import Path
import re
import runpy
import struct

here = Path(__file__).resolve().parent
services = runpy.run_path(str(here/'service-bindings251.py'))
addr, calls, stage, Elf, check = (services[k] for k in ('addr','calls','stage','Elf','check'))
# Only package-specific namespaces. Leave runtime, system and plugin hooks alone.
owners = {
    'libxml2.so.16': rb'(?:xml|html)[A-Za-z0-9_]+',
    'libicuuc.so.78': rb'u[A-Za-z0-9_]+_78',
    'libicui18n.so.78': rb'u[A-Za-z0-9_]+_78',
    'liblangtag-lo.so.1': rb'lt_[A-Za-z0-9_]+',
    'liborcus-0.21.so.0': rb'_ZNK?5orcus[A-Za-z0-9_]+',
    'liborcus-parser-0.21.so.0': rb'_ZNK?5orcus[A-Za-z0-9_]+',
    'libwpd-0.10-lo.so.10': rb'_ZNK?[0-9]+W[Pp][A-Za-z0-9_]+',
    'libodfgen-0.1-lo.so.1': rb'_ZNK?[0-9]+O[dD][A-Za-z0-9_]+',
    'libraptor2-lo.so.0': rb'raptor_[A-Za-z0-9_]+',
    'librasqal-lo.so.3': rb'rasqal_[A-Za-z0-9_]+',
    'librdf-lo.so.0': rb'librdf_[A-Za-z0-9_]+',
}


def inventory(tree, sdk):
    program = tree/'libreoffice/program'
    counts = Counter()
    images = {}
    for name in owners:
        path = program/name
        check(path.is_file() and not path.is_symlink(),name)
        image = images[name] = Elf(path.read_bytes())
        counts.update(image.names)
    outside = addr['scope'](tree,sdk,compared=owners,include_refs=True)
    outside.update(addr['Executable']((program/stage['main']).read_bytes()).names)
    _, other = services['utilities'](tree,program,include_refs=True)
    outside.update(other)
    return images, {key for key,n in counts.items() if key and n==1 and key not in outside}


def plan(name, image, private):
    # Validate the reserved entries, PLT geometry, DT_JMPREL, delay slots,
    # relocations and instruction indexes before considering a single edit.
    slots = list(calls['slots'](image,{}))
    dynamic = list(struct.iter_unpack('>II', image.bytes('.dynamic')))
    check(not any(tag==24 or (tag==30 and val&8) or (tag==0x6ffffffb and val&1)
                  for tag,val in dynamic), ('bind-now library',name))
    text = image.sec['.text']
    start, pos, size = text[3:6]
    check(text[1:3]==(1,6) and any(
        t==1 and flags&7==5 and va<=start and start+size<=va+length and pos-off==start-va
        for t,off,va,_,length,_,flags,_ in addr['loads'](image)), 'unmapped text')
    _,_,chains = stage['index']['index'](image)
    exports = {i for chain in chains.values() for i in chain}
    text_id = list(image.sec).index('.text')
    records = struct.iter_unpack('>III',image.bytes('.rela.plt'))
    for (pc,info,_),(at,offset,_) in zip(records,slots,strict=True):
        check(image.unpack('II',at)==calls['unresolved'](offset), ('unexpected PLT',name,pc))
        i = info>>8
        key = image.names[i]
        if (key not in private or not re.fullmatch(owners[name],key) or i in image.now
                or i < image.ds[7] or i not in exports or stage['version'](image,i)!=1):
            continue
        _,value,length,binding,visibility,section = image.sy[i]
        if ((binding,visibility,section)!=(18,0,text_id) or value%4 or length<4
                or length%4 or not start<=value<value+length<=start+size):
            continue
        # The existing second instruction is ba,a to PLT0. It has no
        # live delay slot. Redirect that instruction within the same load
        # bias, preserving the initial sethi and the loader's final nop.
        delta = value-(pc+4)
        if delta%4==0 and -(1<<23)<=delta<1<<23:
            yield at, delta//4, i


def verify(name, before, after, private):
    # Recover the untouched file, decoding disp22 from the installed
    # words and using virtual addresses from the relocation records.
    data = bytearray(after.b)
    count = 0
    for at,_,i in plan(name,before,private):
        word = after.word(at)
        check(word>>22==0x30800000>>22,'expected annulled unconditional branch')
        displacement = (word & 0x1fffff) - (word & 0x200000)
        offset = at-before.sec['.plt'][4]-4
        pc,info,add = after.unpack('III',after.sec['.rela.plt'][4]+offset-48)
        check(info==(i<<8|21) and not add and pc+4+4*displacement==before.sy[i][1],
              'wrong relative call target')
        struct.pack_into('>I',data,at,0x30800000 | (-(offset+4)//4 & 0x3fffff))
        count += 1
    check(count and bytes(data)==before.b, ('unexpected self call changes', name))
    return count


def prepare(tree,sdk):
    images, private = inventory(tree,sdk)
    for name,image in images.items():
        data = bytearray(image.b)
        for at,delta,_ in plan(name,image,private):
            struct.pack_into('>I',data,at,0x30800000 | (delta & 0x3fffff))
        result = bytes(data)
        count = verify(name,image,Elf(result),private)
        print(name,count,'private same-image calls')
        yield name,result
