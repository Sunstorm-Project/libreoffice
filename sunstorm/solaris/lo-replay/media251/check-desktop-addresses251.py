# SPDX-License-Identifier: MPL-2.0
"""Compare an address-bound suite with the unmodified resident-PLT stage."""
from pathlib import Path
import runpy
import struct
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'desktop-addresses251.py'))
check, Elf, Executable, main, stage = (ops[k] for k in ('check','Elf','Executable','main','stage'))
core = runpy.run_path(str(here/'check-resident-core251.py'))


def verify(before, after, exe, excluded, *, private_storage=False, shared_classes=False):
    # Infer the changed locations solely from the difference of the two
    # loader streams. Decode the symbol, version, segment and offset afresh.
    original = list(struct.iter_unpack('>III',before.bytes('.rela.dyn')))
    kept = list(struct.iter_unpack('>III',after.bytes('.rela.dyn')))
    pending = {v for v,_,_ in kept}
    missing = [r for r in original if r[0] not in pending]
    check(missing and len(pending) == len(kept)
          and [r for r in original if r[0] in pending] == kept, 'changed pending relocations')
    check(core['writes'](before)[0]-core['writes'](after)[0] == len(missing),
          'wrong number of loader writes')
    ids = {}
    for i,key in enumerate(exe.names):
        if key in ids:
            ids[key] = None
        else:
            ids[key] = i
    restored = bytearray(after.b)
    changed = set()
    for address,info,addend in missing:
        i = info >> 8
        symbol = before.names[i]
        j = ids.get(symbol)
        pointer = shared_classes and symbol in ops['abi']['tables']
        check(j and symbol not in excluded
              and ((pointer and addend == 8 and info&255 == 3) or
                   (not pointer and not addend and info&255 in (3,20)))
              and stage['version'](before,i) == stage['version'](exe,j) == 1,
              'ineligible symbol or relocation')
        _,value,size,binding,visibility,index = exe.sy[j]
        check(size and value and not visibility and 0 < index < len(exe.sec),
              'invalid desktop definition')
        section = list(exe.sec)[index]
        h = exe.sec[section]
        valid = ((binding == 18 and section == '.text' and not value%4) or
                 (binding == 17 and section in ('.data.rel.ro','.data','.rodata','.bss')) or
                 (binding == 33 and section == '.data.rel.ro' and not value%4 and
                  symbol.startswith((b'_ZTV',b'_ZTI'))))
        if shared_classes:
            valid = (binding == 33 and
                     ((ops['sequence_type'](symbol) and section == '.bss' and size == 4
                       and info&255 == 20 and not value%4) or
                      (symbol in (b'_ZN3rtl7OString5emptyE',b'_ZN3rtl8OUString5emptyE')
                       and section == '.rodata' and h[2] == 2 and size == 12 and not value%4) or
                      (symbol.startswith(b'_ZTS') and section == '.rodata') or
                      (symbol.startswith((b'_ZTI',b'_ZTV')) and section == '.data.rel.ro'
                       and not value%4 and not size%4)))
        if private_storage:
            check(before.image_type == 2 and before is exe, 'not the desktop itself')
            valid = (binding == 33 and symbol.startswith(b'_Z') and
                     section in ('.bss', '.data.rel.ro', '.rodata'))
        check(valid and h[3] <= value and value+size <= h[3]+h[5], 'wrong definition type')
        if pointer:
            check(before.image_type == 3 and size > 8 and section == '.data.rel.ro'
                  and before.sy[i][1:] == (0,0,17,0,0), 'wrong runtime table import')
        elif before.image_type == 2:
            check(i == j and info&255 == 20, 'wrong desktop relocation')
        elif shared_classes:
            _, source, width, info_type, visibility, idx = before.sy[i]
            check(info_type == 33 and visibility == 0 and source and width == size
                  and 0 < idx < len(before.sec) and list(before.sec)[idx] == section,
                  'wrong class definition')
        else:
            check(before.sy[i][1:] == (0,0,16+(binding&15),0,0), 'wrong import')
        keys = ['.got'] if info&255 == 20 else ['.data','.data.rel.ro']
        if pointer:
            keys = ['.data.rel.ro']
        destinations = [row[4]+address-row[3] for row in (before.sec[key] for key in keys)
                        if row[3] <= address and address+4 <= row[3]+row[5]]
        check(len(destinations)==1 and not address%4, 'unmapped destination')
        pos, = destinations
        check(pos not in changed and before.word(pos) == 0 and after.word(pos) == value+addend,
              'wrong desktop address')
        changed.add(pos)
        struct.pack_into('>I',restored,pos,0)

    # Restore only the pointer words, two loader fields, three section
    # fields, and the removed RELA records. All remaining bytes must agree.
    delta = 12*len(missing)
    prior, current = (e.sec['.rela.dyn'] for e in (before,after))
    check(current[3:6] == (prior[3]+delta,prior[4]+delta,prior[5]-delta)
          and after.b[prior[4]:current[4]] == bytes(delta), 'bad relocation header')
    restored[prior[4]:prior[4]+prior[5]] = before.bytes('.rela.dyn')
    start = before.word(32)+40*list(before.sec).index('.rela.dyn')+12
    restored[start:start+12] = before.b[start:start+12]
    edits = {7:delta,8:-delta}
    for n,(tag,val) in enumerate(struct.iter_unpack('>II',before.bytes('.dynamic'))):
        if tag in edits:
            off = before.sec['.dynamic'][4]+8*n+4
            check(after.word(off) == val+edits.pop(tag), 'incorrect dynamic adjustment')
            struct.pack_into('>I',restored,off,val)
    check(not edits and restored == before.b, 'unrelated image change')
    return len(changed),min(changed),missing[0][1]>>8


def reject(fn, reason):
    try:
        fn()
    except ValueError as err:
        check(str(err) == reason, (reason,str(err)))
        return
    raise ValueError('accepted invalid input '+reason)


def flip(image,pos):
    content = bytearray(image.b)
    content[pos] ^= 1
    return type(image)(bytes(content))


def audit(old, new, sdk):
    # old and new are complete installation trees, including native helpers.
    roots = [tree/'libreoffice/program' for tree in (old,new)]
    for p in roots:
        stage['verify'](p)
    clients, funcs = ops['calls']['inventory'](roots[0])
    check(ops['calls']['inventory'](roots[1]) == (clients,funcs), 'changed desktop exports')
    excluded = ops['scope'](old,sdk)
    check(excluded == ops['scope'](new,sdk), 'changed providers')
    exe = Executable((roots[0]/main).read_bytes())
    total = 0
    for name in [main,*clients]:
        ctor = Executable if name == main else Elf
        a,b = [ctor((p/name).read_bytes()) for p in roots]
        n,pos,index = verify(a,b,exe,excluded)
        key = a.names[index]
        def test(image):
            verify(a,image,exe,excluded)
        reject(lambda:test(flip(b,pos)), 'wrong desktop address')
        reject(lambda:test(flip(b,b.sec['.text'][4])), 'unrelated image change')
        reject(lambda:test(flip(b,a.sec['.rela.dyn'][4])), 'bad relocation header')
        reject(lambda:verify(a,b,exe,excluded|{key}), 'ineligible symbol or relocation')
        check(not any(row[3] == key for row in ops['slots'](
            a,ops['definitions'](exe,excluded|{key}))), 'ambiguous binding')
        if name != main:
            ops['calls']['restore'](b,funcs)
        print(name,n,'fixed',core['writes'](a),core['writes'](b),'four rejection checks')
        total += n
    print(len(clients)+1,'images',total,'loader writes resolved')
    probes = runpy.run_path(str(here/'resident-probes251.py'))
    def model(p):
        image = Executable((p/main).read_bytes())
        return probes['measure'](image,probes['streams'](p,image))
    first,last = map(model,roots)
    for key in first:
        check(all(a>=b for a,b in zip(first[key],last[key],strict=True)), ('lookup regression',key))
        if first[key] != last[key]:
            print('model',key,first[key],last[key])


if __name__ == '__main__':
    old,new,*sdk = map(Path,sys.argv[1:])
    audit(old,new,sdk)
