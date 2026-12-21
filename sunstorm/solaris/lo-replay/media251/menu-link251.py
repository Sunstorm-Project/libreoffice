# SPDX-License-Identifier: MPL-2.0
"""Replace the three framework menu inputs of the 334 resident link."""
from bisect import bisect_right
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import runpy
import struct
import sys

here = Path(__file__).resolve().parent
place = runpy.run_path(str(here/'window-place251.py'))
stage, block, check = (place[k] for k in ('ops', 'block', 'check'))
cluster = runpy.run_path(str(here/'cluster-writes251.py'))
units = ('menubarmanager251.o', 'framework/source/uielement/menubarwrapper.o',
         'framework/source/fwe/xml/menudocumenthandler.o')
view = 'svx/source/sdr/contact/viewcontact.o'


def inputs(old, folder):
    lines = (old/'body').read_text().splitlines()
    paths = {}
    for suffix in units:
        source, = [p for p in lines if p.endswith('/'+suffix)]
        name = Path(source).name
        dest = folder/'objects'/name
        original = Path(source).read_bytes()
        check((folder/'controls'/name).read_bytes() == original, ('control differs', name))
        check(dest.is_file() and str(dest) not in lines and dest.read_bytes() != original,
              ('missing or unchanged candidate', name))
        paths[source] = str(dest)
    return paths


def new_rtti(obj):
    # Inspect the candidate's local type descriptors. Each new type must
    # point at an existing C++ ABI vtable at the start of the descriptor.
    data, headers, names = block['sections'](Path(obj))
    check(data[16:18] == b'\0\1', 'not a SPARC object')
    table = headers[names.index('.symtab')]
    strings = headers[table[6]][4]
    result = {}
    for off, addr, size, info, _, sh in struct.iter_unpack(
            '>IIIBBH', data[table[4]:table[4]+table[5]]):
        if not 0 < sh < len(headers) or info & 15 != 1 or size < 8:
            continue
        name = data[strings+off:data.index(b'\0', strings+off)]
        if name.startswith(b'_ZTI') and b'MenuRows251' in name:
            check(names[sh].startswith('.data.rel.ro') and addr % 4 == 0 and
                  addr+size <= headers[sh][5], ('bad menu type descriptor', name))
            key = names[sh], addr
            check(key not in result, ('ambiguous type descriptor', key))
            result[key] = name
    return result


def groups(path):
    # Compare ET_REL groups by signature and member order. Relocation indices
    # are object-local, so use the referenced symbol name, type and offset.
    data, headers, names = block['sections'](Path(path))
    check(data[16:20] == b'\0\1\0\2', ('not a SPARC object',path))
    index = names.index('.symtab')
    tab = headers[index]
    base = headers[tab[6]][4]

    def symbol(i):
        off, value, size, info, other, sh = struct.unpack_from('>IIIBBH',data,tab[4]+16*i)
        name = data[base+off:data.index(0,base+off)].decode() or names[sh]
        return name, value, size, info, other

    result = {}
    for h in headers:
        if h[1] != 17:
            continue
        flags, *ids = struct.unpack_from('>'+str(h[5]//4)+'I',data,h[4])
        sig = symbol(h[7])
        check(flags == 1 and h[6] == index and sig[0] not in result, ('group',sig))
        members = []
        for i in ids:
            t = headers[i]
            content = data[t[4]:t[4]+t[5]]
            if t[1] == 4:
                check(t[6] == index and t[7] in ids, ('relocation member',sig))
                content = (names[t[7]],[(off,info&255,symbol(info>>8)[0],add)
                           for off,info,add in struct.iter_unpack('>IIi',content)])
            members.append((names[i],t[1:3],t[8:],content))
        result[sig[0]] = sig,members
    return result


def transfers(old,paths):
    # Earlier XML code now instantiates helpers previously supplied by two
    # later inputs. Preserve the old order by changing only the owner.
    body = (old/'body').read_text().splitlines()
    src, = [p for p in paths if p.endswith('/menudocumenthandler.o')]
    xml = paths[src]
    candidate = groups(xml)
    helper = 'N4cppu14WeakImplHelperIJN3com3sun4star9container15XIndexContainerEEE'
    factory = 'N3com3sun4star4lang23XSingleComponentFactoryE'
    fn = '_Z'+helper
    known = {
        'itemcontainer.o': ['_ZTI'+helper+'E','_ZTS'+helper+'E','_ZTV'+helper+'E',
            '_ZN3rtl15StaticAggregateIN4cppu10class_dataENS1_6detail13ImplClassDataINS1_'
            '14WeakImplHelperIJN3com3sun4star9container15XIndexContainerEEEEJSA_EEEE3getEv',
            fn+'14queryInterfaceERKNS3_3uno4TypeE', fn+'7releaseEv', fn+'7acquireEv',
            fn+'8getTypesEv',fn+'19getImplementationIdEv'],
        'rootitemcontainer.o': ['_ZTI'+factory,'_ZTS'+factory,
                                '_ZN9framework14ShareableMutex8MutexRef7releaseEv']}
    moved = {}
    for unit, signatures in known.items():
        owner, = [p for p in body if p.endswith('/framework/source/fwi/uielement/'+unit)]
        check(body.index(src) < body.index(owner), ('unexpected COMDAT precedence',owner))
        original = groups(owner)
        for name in signatures:
            if name not in candidate:
                continue
            left, right = original[name], candidate[name]
            section = left[1][0][0]
            if left != right:
                # GCC emits the default byte-sequence constructor out of
                # line in this instance. Pin the exact two code sequences.
                check(name == fn+'19getImplementationIdEv' and
                      left[0] == (name,0,104,34,2) and right[0] == (name,0,24,34,2)
                      and len(left[1]) == len(right[1]) == 2
                      and [m[:3] for m in left[1]] == [m[:3] for m in right[1]]
                      and sha256(left[1][0][3]).hexdigest() ==
                      'd26c389c190588e989661dcba8d81d18c449bcefe5f4e6a8766a69fe863be8a0'
                      and sha256(right[1][0][3]).hexdigest() ==
                      '3bd1cd6aeca206f45a32e5cd759d143350b49b01d856bf0d8eac258332f59466'
                      and right[1][1][3] ==
                      (section,[(8,18,'_ZN3com3sun4star3uno8SequenceIaEC1Ev',0)]),
                      ('unexpected COMDAT difference',name))
            if section.startswith('.rodata.'):
                continue  # No explicit selector for these type names.
            moved[xml,section] = (owner,len(left[1][0][3]),len(right[1][0][3]))
    return moved


def plt_slots(e):
    # ELF32 SPARC PLT starts with four reserved entries, then 12-byte
    # jump slots in RELA order and a terminal instruction. Weak references
    # must retain a zero value, even when a PLT slot is present.
    base,_,size = e.sec['.plt'][3:6]
    rel = e.sec['.rela.plt']
    check(rel[6:8] == (list(e.sec).index('.dynsym'),list(e.sec).index('.plt'))
          and size == 48+rel[5]+4 and rel[9] == 12, 'PLT layout')
    slots = {}
    for n,(addr,info,add) in enumerate(struct.iter_unpack('>IIi',e.bytes('.rela.plt'))):
        i = info>>8
        sym = e.sy[i]
        check(info&255 == 21 and add == 0 and addr == base+48+12*n and
              i not in slots and sym[5] == 0 and sym[3] in (18,34) and
              sym[1] == (addr if sym[3] == 18 else 0), ('SPARC JMP_SLOT',n,e.names[i]))
        slots[i] = addr-base
    check(set(slots)==e.plt,'incomplete PLT')
    return slots


def dynamics(e):
    result = []
    fields = {3:('.plt',3),7:('.rela.dyn',3),8:('.rela.dyn',5),23:('.rela.plt',3)}
    for tag,val in struct.iter_unpack('>II',e.bytes('.dynamic')):
        if tag in fields:
            k,index = fields[tag]
            # SunOS DT_RELASZ includes the trailing PLT relocation range.
            expected = e.sec[k][index] + (e.sec['.rela.plt'][5] if tag==8 else 0)
            check(val == expected, ('dynamic address or size',tag))
            val = k
        if tag in (12,13):
            sym = b'_init' if tag == 12 else b'_fini'
            check(val == e.sy[e.names.index(sym)][1],('dynamic function',sym))
            val = sym
        result.append((tag,val))
    return result


def menu_tables(paths,rows):
    # Trial3 puts .data.rel.ro at page offset 0xd08. Place this contiguous
    # 2304-byte group of clean menu tables before the write cluster to
    # improve its page alignment with no padding or unrelated reordering.
    prefix = ('.data.rel.ro._ZTCN9framework14MenuBarManagerE0_',
              '.data.rel.ro._ZTVN9framework14MenuBarManagerE',
              '.data.rel.ro._ZTVN4cppu21ImplInheritanceHelperIN9framework26UIConfigElementWrapperBaseE',
              '.data.rel.ro._ZTVN9framework14MenuBarWrapperE',
              '.data.rel.ro._ZTVN9framework24OReadMenuDocumentHandlerE',
              '.data.rel.ro._ZTVN9framework19OReadMenuBarHandlerE',
              '.data.rel.ro._ZTVN9framework16OReadMenuHandlerE',
              '.data.rel.ro._ZTVN9framework21OReadMenuPopupHandlerE',
              '.data.rel.ro._ZTVN9framework27ReadMenuDocumentHandlerBaseE')
    chosen = [k for k in rows if k[0] in paths.values() and k[1].startswith(prefix)]
    check(len(set(chosen)) == len(chosen) == 10,'missing or duplicate menu tables')
    return chosen


def order(old, new, paths):
    script = (old/'order.ld').read_text().replace(str(old)+'/', str(new)+'/')
    for source, dest in paths.items():
        check(script.count(source+'(') and script.count(source) == script.count(source+'('),
              ('missing or ambiguous selectors', source))
        script = script.replace(source+'(', dest+'(')
    for (target,section),(owner,_,_) in transfers(old,paths).items():
        key = owner+'('+section+')'
        replacement = target+'('+section+')'
        check(script.count(key) == 1 and replacement not in script, ('missing COMDAT selector',key))
        script = script.replace(key,replacement)
    # Keep newly written type info near the old XML reader RTTI, in the
    # first cluster. Do not move any existing selector or add a wildcard.
    xml = next(p for p in paths.values() if p.endswith('/menudocumenthandler.o'))
    anchor = '  '+xml+'(.data.rel.ro._ZTIN9framework24OReadMenuDocumentHandlerE)\n'
    check(script.count(anchor) == 1, 'unknown menu type placement')
    keys = sorted({xml+'('+section+')' for section, _ in new_rtti(xml)})
    extra = ''.join('  '+k+'\n' for k in keys if k not in script)
    head,rest = script.replace(anchor,anchor+extra).split('.data.rel.ro : {\n')
    middle,tail = rest.split('\n}',1)
    lines = middle.splitlines()
    keys = [tuple(line.strip()[:-1].split('(',1)) for line in lines]
    clean = menu_tables(paths,keys)
    rows = [line for key,line in zip(keys,lines) if key in clean]
    rows.extend(line for key,line in zip(keys,lines) if key not in clean)
    return head+'.data.rel.ro : {\n'+'\n'.join(rows)+'\n}'+tail


def prepare(old, new, folder):
    for path in (old,new,folder):
        check(path.is_absolute() and re.fullmatch(r'/[A-Za-z0-9_./+-]+',str(path)),
              ('unsafe link path', path))
    paths = inputs(old, folder)
    # resident-core251.sh starts from the merged link. The 334 link also
    # contains the ViewContact overlay, which must survive unchanged.
    merged = (new/'body').read_text().splitlines()
    before = (old/'body').read_text().splitlines()
    diff = [(x,y) for x,y in zip(merged,before,strict=True) if x != y]
    check(len(diff) == 1 and all(p.endswith('/'+view) for p in diff[0]),
          ('unexpected change to merged inventory', diff[:5]))
    (new/'body').write_text(''.join(paths.get(p,p)+'\n' for p in before))
    (new/'order.ld').write_text(order(old,new,paths))


def text_map(old, new, a, b, paths):
    def sections(root, exe, output=None):
        start, _, size = exe.sec['.text'][3:6]
        for pos, n, obj, part in place['layout'](root/'exec.map', start, size):
            check(pos % 4 == n % 4 == 0, ('unaligned code', obj, part))
            if output is not None:
                print(f'0x{pos:08x} 0x{n:x} {obj}',file=output)
            yield (obj,part), (pos,n)
    before = list(sections(old,a))
    with (new/'menu.link').open('w') as out:
        print(sha256(b.bytes('.text')).hexdigest(), '-', file=out)
        after = list(sections(new,b,out))
    prior = {**{v:k for k,v in paths.items()},
             **{str(new/k):str(old/k) for k in ('entry.o','bind.o')}}
    moved = transfers(old,paths)
    def normalized(rows):
        seen = set()
        for (o,s),(pos,n) in rows:
            if (o,s) in moved:
                owner,oldsize,newsize = moved[o,s]
                check(n == newsize and first[owner,s][1] == oldsize, ('COMDAT size',s))
                seen.add((o,s))
                yield (owner,s),(pos,oldsize)
            else:
                yield (prior.get(o,o),s),(pos,n)
        check(seen == {k for k in moved if k[1].startswith('.text.')},'missing live COMDAT')
    first = dict(before)
    after = list(normalized(after))
    first, second = dict(before), dict(after)
    check(len(first) == len(before) and len(second) == len(after), 'ambiguous text association')
    def stable(rows, other):
        return [(key,n) for key,(_,n) in rows if key[0] not in paths and key in other]
    check(stable(before,second) == stable(after,first), 'unrelated text order or size changed')
    # Some new calls retain previously discarded helpers. Report the
    # additions and removals separately from the three replacement inputs.
    for label, rows, other in [('removed',first,second), ('added',second,first)]:
        changed = sorted(k for k in rows if k not in other and k[0] not in paths)
        print(label, len(changed), 'other text contributions', sum(rows[k][1] for k in changed))
        with (new/(label+'.tsv')).open('w') as out:
            for key in changed:
                print(*key, rows[key][1], sep='\t',file=out)
    check(set(paths) <= {o for o,s in second}, 'menu object missing from live code')
    starts = [addr for _,(addr,_) in before]
    expected, actual = map(stage['targets'],(a,b))
    check(expected.keys() == actual.keys(), 'changed exported functions')
    for name, pos in expected.items():
        i = bisect_right(starts, pos)-1
        key,(start,size) = before[i]
        check(i >= 0 and 0 <= pos-start < size and key in second and
              second[key][0]+pos-start == actual[name], ('changed export target', name))


def writes(old, new, paths):
    (prev,first),(curr,second) = [cluster['inputs'](p) for p in (old,new)]
    moved = transfers(old,paths)
    tables = menu_tables(paths,curr)
    sizes = [72,80,284,544,564,152,152,152,152,152]
    check(list(curr)[:10] == tables and [curr[k][1] for k in tables] == sizes and
          min(second)-curr[tables[0]][0] == sum(sizes),'unexpected menu table placement')
    for (obj,section),(owner,n,m) in moved.items():
        if section.startswith('.data.rel.ro.'):
            check(prev[owner,section][1]==n==m==curr[obj,section][1] and
                  (owner,section) not in curr and (obj,section) not in prev,
                  ('COMDAT source mismatch',section))
    xml = next(p for p in paths.values() if p.endswith('/menudocumenthandler.o'))
    types = new_rtti(xml)
    prior = {**{v:k for k,v in paths.items()}, str(new/'bind.o'):str(old/'bind.o')}
    present = Counter(first.values())
    added = {}
    for (obj,section),offset,rel in second.values():
        owner = moved[obj,section][0] if (obj,section) in moved else prior.get(obj,obj)
        entry = ((owner,section),offset,rel)
        if present[entry]:
            present[entry] -= 1
            continue
        check(obj == xml and (section,offset) in types and
              rel == ('_ZTVN10__cxxabiv120__si_class_type_infoE',8),
              ('unexpected extra relocation',entry))
        name = types[section,offset]
        check(name not in added, 'duplicate menu type write')
        added[name] = rel
    check(not +present, ('lost relocation', (+present).most_common(3)))
    pages = [len({p//4096 for p in table}) for table in (first,second)]
    check(pages[1] <= pages[0], ('more externally written pages',pages))
    print(len(first),'to',len(second),'external writes on',pages,'pages')
    print('new private RTTI', sorted(added))


def verify(old, new, folder):
    paths = inputs(old,folder)
    for name in ('entry.o','bind.o','pool.bin','pool.o','libsofficeapp.so'):
        check((old/name).read_bytes()==(new/name).read_bytes(),name)
    before = (old/'body').read_text().splitlines()
    check((new/'body').read_text().splitlines()==[paths.get(k,k) for k in before],
          'unrelated link change')
    check((new/'order.ld').read_text()==order(old,new,paths),'unrelated selector change')
    a,b = [stage['Executable']((p/'soffice.bin').read_bytes()) for p in (old,new)]
    for name in ('.dynstr','.hash','.gnu.version','.gnu.version_r'):
        check(a.bytes(name)==b.bytes(name),('lookup section changed',name))
    check(a.names==b.names,'dynamic name order changed')
    slots = plt_slots(a)
    check(slots==plt_slots(b) and a.bytes('.plt')==b.bytes('.plt'), 'changed PLT slots')
    check(dynamics(a)==dynamics(b),'changed dynamic tags or DSO order')
    for i,(x,y) in enumerate(zip(a.sy,b.sy,strict=True)):
        check(x[0]==y[0] and x[2:]==y[2:], ('dynamic symbol changed',a.names[i],x,y))
        if x[5]==0 and i not in slots:
            check(x==y,('changed import',a.names[i]))
    check(stage['lookup']['requests'](a)==stage['lookup']['requests'](b),
          'eager lookup order changed')
    check(a.plt==b.plt and a.now==b.now,'dynamic lookup sets changed')
    text_map(old,new,a,b,paths)
    writes(old,new,paths)
    print(len(a.names),'symbol entries, text bytes',len(a.bytes('.text')),len(b.bytes('.text')))


if __name__=='__main__':
    {'prepare':prepare,'verify':verify}[sys.argv[1]](*map(Path,sys.argv[2:]))
