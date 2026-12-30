# SPDX-License-Identifier: MPL-2.0
"""Resolve private desktop address slots in the final, inseparable SS2 package."""
from collections import Counter
from pathlib import Path
import runpy
import struct

here = Path(__file__).resolve().parent
calls = runpy.run_path(str(here/'resident-calls251.py'))
abi = runpy.run_path(str(here/'check-class-runtime251.py'))
stage = calls['stage']
Elf, Executable, check, main = (stage[k] for k in ('Elf', 'Executable', 'check', 'main'))
audit = stage['resident']['audit']


def scope(tree, sdk, *, include_refs=False, compared=()):
    # Include optional modules, the alternate SAL path, native helper and
    # transitive Solaris providers. No target-side discovery or preloading.
    program = tree/'libreoffice/program'
    paths = {p.name:p for p in program.iterdir() if p.is_file() and '.so' in p.name}
    paths[main] = program/main
    if include_refs or compared:
        # Inspect both SAL variants for private executable storage.
        paths['program-sal'] = paths['libuno_sal.so.3']
    paths['libuno_sal.so.3'] = tree/'pipewake/libuno_sal.so.3'
    if (tree/'font-cache251').is_file():
        paths['font-cache251'] = tree/'font-cache251'
    seen, elsewhere = set(), set()
    pending = list(paths)
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        check(Path(name).name == name, name)
        if name not in paths:
            paths[name] = next((d/name for d in sdk if (d/name).is_file()), None)
            check(paths[name], ('missing dependency', name))
        obj = audit['Image'](paths[name])
        if name != main and name not in compared:
            elsewhere.update(s.encode('ascii') for s in obj.defs)
            if include_refs:
                elsewhere.update(s.encode('ascii') for s in obj.refs | obj.weak_refs)
        pending.extend(obj.needed)
    return elsewhere


def loads(e):
    check(e.unpack('H',42)[0] == 32, 'unexpected program header size')
    return [e.unpack('8I',e.word(28)+32*i) for i in range(e.unpack('H',44)[0])]


def definitions(e, elsewhere, *, private_storage=False):
    names = Counter(e.names)
    headers = loads(e)
    sections = list(e.sec)
    result = {}
    for i,(_,address,length,info,other,idx) in enumerate(e.sy):
        name = e.names[i]
        if (not name or name in elsewhere or names[name] != 1 or other or not length
                or not address or not 0 < idx < len(sections) or stage['version'](e,i) != 1):
            continue
        section = sections[idx]
        if private_storage:
            # Only the executable's own GOT can use this pass. The object
            # may be byte-aligned, but its GOT pointer must be word-aligned.
            if (e.image_type != 2 or info != 33 or not name.startswith(b'_Z')
                    or section not in ('.rodata', '.data.rel.ro', '.bss')):
                continue
        elif info == 18 and section == '.text':
            check(address % 4 == 0, 'unaligned function')
        elif info == 17 and section in ('.rodata','.data.rel.ro','.data','.bss'):
            pass
        elif (info == 33 and section == '.data.rel.ro' and name.startswith((b'_ZTI',b'_ZTV'))):
            # Only unambiguous C++ typeinfo and vtables in the main program.
            # Never materialize a second copy or bind a weak import.
            check(address % 4 == 0, 'unaligned type information')
        else:
            continue
        h = e.sec[section]
        check(h[2]&2 and h[3] <= address and address+length <= h[3]+h[5] and
              any(t == 1 and flags&4 and va <= address and address+length <= va+mem
                  for t,_,va,_,_,mem,flags,_ in headers), ('unmapped definition',name))
        result[name] = (address,info & 15)
    return result


def layout(e):
    dyn = e.sec['.rela.dyn']
    plt = e.sec['.rela.plt']
    tags = {}
    for i,(tag,value) in enumerate(struct.iter_unpack('>II',e.bytes('.dynamic'))):
        if not tag:
            break
        if tag in (2,7,8,9,20,23,0x6ffffff9):
            check(tag not in tags, 'duplicate relocation tag')
            tags[tag] = (value, e.sec['.dynamic'][4]+8*i+4)
    for h in (dyn,plt):
        check(h[1] == 4 and h[2]&2 and h[9] == 12 and h[5]%12 == 0 and
              h[4]+h[5] <= len(e.b) and any(t == 1 and flags&4 and pos <= h[4]
              and h[4]+h[5] <= pos+sz and h[3]-va == h[4]-pos
              for t,pos,va,_,sz,_,flags,_ in loads(e)), 'bad relocation segment')
    check([tags[k][0] for k in (2,7,8,9,20,23)] ==
          [plt[5],dyn[3],dyn[5]+plt[5],12,7,plt[3]] and
          dyn[3]+dyn[5] == plt[3] and dyn[4]+dyn[5] == plt[4], 'bad relocation range')
    if e.image_type == 3:
        stage['rel']['groups'](e)
    else:
        check(0x6ffffff9 not in tags and not any(info&255 in (19,22) for _,info,_
              in stage['lookup']['relocations'](e)), 'unexpected desktop base relocation')
    return tags


def sequence_type(name):
    # The template's type-reference pointer only. Excludes function-local
    # caches, initialization guards, explicit specializations and TLS.
    return name.startswith(b'_ZN3com3sun4star3uno8SequenceI') and name.endswith(b'E7s_pTypeE')


def slots(e, targets, *, shared_classes=False, module_objects=False, local_udk=False):
    check(not local_udk or module_objects, 'UDK addresses must remain local')
    check(not module_objects or (not shared_classes and e.image_type == 3),
          'private objects require a module')
    seen = set()
    headers = loads(e)
    for v,info,addend in struct.iter_unpack('>III',e.bytes('.rela.dyn')):
        index,kind = info >> 8,info & 255
        check(v not in seen and not v%4 and index < len(e.sy), 'invalid loader slot')
        seen.add(v)
        name = e.names[index]
        if not index or name not in targets or stage['version'](e,index) != (2 if local_udk else 1):
            continue
        if (shared_classes or module_objects) and sequence_type(name) and kind != 20:
            continue
        address, typ = targets[name]
        pointer = shared_classes and name in abi['tables']
        if module_objects:
            # Targets must be approved by the closed-package ownership
            # pass. Ordinary storage is addressed only through its GOT.
            _, base, size, binding, other, section = e.sy[index]
            if typ == 2:
                # An exact method entry in a private dispatch table. Never
                # convert an imported address, GOT/PLT call or displacement.
                if (kind != 3 or addend or index in e.plt or base != address
                        or binding not in (18,34) or not section or other or not size):
                    continue
                h = e.sec['.data.rel.ro']
                if not h[3] <= v <= h[3]+h[5]-4:
                    continue
            elif (typ != 1 or base != address or not section or other
                    or binding not in (17, 33) or not size):
                continue
            elif addend:
                # A secondary vtable address point must still name a
                # complete, aligned word inside this exact definition.
                if (kind != 3 or not name.startswith(b'_ZTV') or binding != 33
                        or addend % 4 or addend < 8 or addend + 4 > size):
                    continue
                address += addend
            elif kind != 20 and not name.startswith((b'_ZTV', b'_ZTI', b'_ZTS')):
                continue
        elif pointer:
            # Only the three matched GCC class descriptors have an audited
            # nonzero displacement. Keep the executable's GOT dynamic.
            if e.image_type == 2:
                continue
            check(e.image_type == 3 and typ == 1 and kind == 3 and addend == 8
                  and e.sy[index][1:] == (0,0,17,0,0), 'unexpected class pointer')
            address += addend
        elif addend:
            continue
        elif e.image_type == 2:
            if kind != 20 or not e.sy[index][-1] or e.sy[index][1] != address:
                continue
        elif shared_classes:
            # The matched client and desktop each define the same weak object.
            # Only a definition validated by the class inventory can participate.
            if typ != 1 or e.sy[index][3:5] != (33,0) or not e.sy[index][-1]:
                continue
        elif e.sy[index][1:] != (0,0,16+typ,0,0):
            continue
        if kind not in (3,20):
            continue
        matches = []
        sections = ('.got',) if kind == 20 else ('.data.rel.ro','.data')
        for section in (('.data.rel.ro',) if pointer else sections):
            h = e.sec[section]
            if h[3] <= v and v+4 <= h[3]+h[5]:
                offset = h[4]+v-h[3]
                check(h[1] == 1 and h[2]&3 == 3 and any(t == 1 and flags&2
                      and pos <= offset and offset+4 <= pos+length and v-va == offset-pos
                      for t,pos,va,_,length,_,flags,_ in headers), 'unmapped address slot')
                matches.append(offset)
        check(len(matches) == 1 and e.word(matches[0]) == 0, 'unexpected address seed')
        yield v,matches[0],address,name


def place(e, targets, *, shared_classes=False):
    tags = layout(e)
    rows = list(slots(e,targets,shared_classes=shared_classes))
    fixed = {v for v,_,_,_ in rows}
    check(fixed and len(fixed) == len({off for _,off,_,_ in rows}), 'review address slots')
    data = bytearray(e.b)
    for _,offset,address,_ in rows:
        struct.pack_into('>I',data,offset,address)
    # Leave the PLT and all segment boundaries intact. DT_RELA and sh_addr
    # are virtual addresses, distinct from file positions in the executable.
    rela = e.sec['.rela.dyn']
    kept = b''.join(struct.pack('>III',v,i,a) for v,i,a in
                    struct.iter_unpack('>III',e.bytes('.rela.dyn')) if v not in fixed)
    delta = len(rows)*12
    start = rela[4]
    data[start:start+rela[5]] = bytes(delta)+kept
    for tag,step in ((7,delta),(8,-delta)):
        value,pos = tags[tag]
        struct.pack_into('>I',data,pos,value+step)
    header = e.word(32)+40*list(e.sec).index('.rela.dyn')
    check(e.unpack('10I',header) == rela, 'section index changed')
    struct.pack_into('>III',data,header+12,rela[3]+delta,start+delta,len(kept))
    after = type(e)(bytes(data))
    layout(after)
    check(after.bytes('.rela.dyn') == kept and after.bytes('.rela.plt') == e.bytes('.rela.plt')
          and not list(slots(after,targets,shared_classes=shared_classes)), 'incomplete address placement')
    return after,rows


def prepare(tree, sdk):
    program = tree/'libreoffice/program'
    clients,_ = calls['inventory'](program)
    exe = Executable((program/main).read_bytes())
    targets = definitions(exe,scope(tree,sdk))
    for name in [main,*clients]:
        before = exe if name == main else stage['rel']['read_image'](program,name)
        after,rows = place(before,targets)
        print(name,'desktop addresses',len(rows),'unique',len({r[3] for r in rows}))
        yield name,after.b
