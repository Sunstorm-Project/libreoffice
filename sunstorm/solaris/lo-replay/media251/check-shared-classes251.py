# SPDX-License-Identifier: MPL-2.0
"""Check the final SS2 class bindings against a complete pre-class stage."""
from collections import Counter
from pathlib import Path
import runpy
import struct
import sys

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'shared-classes251.py'))
bound = runpy.run_path(str(here/'bound-layout251.py'))
stage, audit, main, check = (ops[k] for k in ('stage','audit','main','check'))


def resolve(exe, name, *, local_object=False, local_method=False, local_udk=False):
    check(not local_udk or (exe.image_type == 3 and (local_object or local_method)),
          'nonlocal UDK resolution')
    # Independent SysV ELF hash walk in the first image searched. No
    # target dictionary, iteration order or symbol from the changed file.
    value = 0
    for b in name:
        value = 16*value + b
        value = (value ^ ((value & 0xf0000000) >> 24)) & 0x0fffffff
    base = exe.sec['.hash'][4]
    buckets, count = exe.unpack('II',base)
    i = exe.word(base+8+4*(value%buckets))
    seen = set()
    while i:
        check(i < count and i not in seen, 'invalid SysV link')
        seen.add(i)
        key, addr, size, info, other, index = exe.unpack('IIIBBH',exe.ds[4]+16*i)
        if exe.t[key:exe.t.index(0,key)] == name:
            if local_method:
                check(not local_object and exe.image_type==3 and info in (18,34)
                      and i not in exe.plt and list(exe.sec)[index]=='.text',
                      'invalid method resolution')
            else:
                check(info == 33 or (local_object and exe.image_type == 3 and info == 17),
                      'ambiguous class resolution')
            check(index and addr and size and not other and
                  stage['version'](exe,i) == (2 if local_udk else 1), 'ambiguous class resolution')
            return addr
        i = exe.word(base+8+4*(buckets+i))
    raise ValueError('absent class in executable')


def targets(image, other, exe, allowed):
    kept = {v for v,_,_ in struct.iter_unpack('>III', other.bytes('.rela.dyn'))}
    counts = Counter()
    for v,info,addend in struct.iter_unpack('>III', image.bytes('.rela.dyn')):
        if v in kept:
            continue
        symbol = image.names[info >> 8]
        check(symbol in allowed, 'unexpected prebound object')
        pointer = symbol in ops['tables']
        if pointer:
            check(image.image_type == 3 and info&255 == 3 and addend == 8 and
                  image.sy[info>>8][1:] == (0,0,17,0,0), 'wrong address point')
            start, _, size = image.sec['.data.rel.ro'][3:6]
            check(start <= v <= start+size-4, 'misplaced class address point')
        else:
            check(not addend and symbol not in ops['classes'], 'unexpected class offset')
        sections = [s for s in ops['addr']['loads'](image) if s[0] == 1 and s[6]&2
                    and s[2] <= v and v+4 <= s[2]+s[4]]
        check(len(sections)==1, 'missing writable segment')
        _, off, addr, *_ = sections[0]
        address = resolve(exe,symbol)
        check(other.word(off+v-addr) == address+addend, 'executable search mismatch')
        if pointer:
            counts['address points'] += 1
        elif symbol in ops['empty_strings']:
            for obj in (image, exe):
                value = resolve(obj,symbol)
                record = obj.sy[obj.names.index(symbol)]
                data = obj.sec['.rodata']
                offset = data[4]+value-data[3]
                check(record[2] == 12 and not value%4 and data[2] == 2
                      and list(obj.sec)[record[-1]] == '.rodata'
                      and data[3] <= value <= data[3]+data[5]-12
                      and obj.unpack('3I',offset) == (0x40000000,0,0)
                      and any(t == 1 and flags&6 == 4 and va <= value <= va+length-12
                              and value-va == offset-pos for t,pos,va,_,length,_,flags,_
                              in ops['addr']['loads'](obj)), 'invalid RTL empty string')
            counts['empty strings'] += 1
        elif ops['addr']['sequence_type'](symbol):
            check(info&255 == 20, 'sequence cache reference outside GOT')
            for obj in (image, exe):
                _,value,size,_,_,index = obj.sy[obj.names.index(symbol)]
                section = obj.sec['.bss']
                check(list(obj.sec)[index] == '.bss' and section[1:3] == (8,3)
                      and size == 4 and value%4 == 0 and section[3] <= value <= section[3]+section[5]-4,
                      'sequence cache storage')
                check(sum(t == 1 and flags&6 == 6 and va+filelen <= value <= va+memlen-4
                          for t,_,va,_,filelen,memlen,flags,_ in ops['addr']['loads'](obj)) == 1,
                      'sequence cache outside zero fill')
            counts['sequence'] += 1
        else:
            counts[symbol[:4].decode()] += 1
    return counts


def check_locals(program,allowed):
    # The split presentation filters and Calc dialogs carry local copies
    # that still have their own loader writes. None can be redirected.
    total = Counter()
    for name in ('libsstpptin.so','libsstpptout.so','libsstscdialogs.so'):
        image = stage['Elf']((program/name).read_bytes())
        local = {key:i for i,key in enumerate(image.names[:image.ds[7]])
                 if key in allowed and image.sy[i][3]==1}
        check(local and set(local.values()) & image.now,('missing local type',name))
        entries,blocked = ops['inventory'](image)
        check(local.keys().isdisjoint(entries.keys() | blocked),'local RTTI participates in lookup')
        check(not list(ops['addr']['slots'](image,{k:allowed[k] for k in local},
                                           shared_classes=True)),'bound local RTTI')
        key = min(local)
        i = local[key]
        for field in (17,33):
            data = bytearray(image.b)
            data[image.ds[4]+16*i+12] = field
            yes,no = ops['inventory'](type(image)(bytes(data)))
            check(key in no and key not in yes,'accepted inconsistent symbol binding')
        total[name] += len(local)
    print('isolated local RTTI',dict(total))


def check_helper(program, allowed):
    for provider in sorted(ops['udk_providers']):
        check_provider(program,allowed,provider)


def check_provider(program,allowed,provider):
    # Distinguish later providers from clients. Even when the definition
    # is compatible, no relocation with version index 2 may be removed.
    image = stage['Elf']((program/provider).read_bytes())
    known,blocked = ops['inventory'](image,provider=provider)
    plain,ordinary_blocked = ops['inventory'](image)
    extra = known.keys()-plain.keys()
    check(extra and extra <= ordinary_blocked and extra.isdisjoint(blocked)
          and extra & allowed.keys(), 'missing helper type witnesses')
    for key in extra:
        i = image.names.index(key)
        check((key in ops['support_rtti'] or (provider==ops['helper'] and
               (key.startswith((b'_ZTIN3com3sun4star',b'_ZTSN3com3sun4star')) or key in ops['helper_rtti'])))
              and image.sy[i][3:5] == (33,0) and stage['version'](image,i) == 2,
              'unexpected versioned type')
    check(not list(ops['addr']['slots'](image,{k:allowed[k] for k in extra & allowed.keys()},
                                        shared_classes=True)), 'bound versioned helper')
    samples = {min(extra & allowed.keys())}
    if provider == ops['helper']:
        # Challenge one implementation type and one name as well as UNO.
        witnesses = extra & allowed.keys() & ops['helper_rtti']
        for prefix in (b'_ZTI', b'_ZTS'):
            samples.add(min(k for k in witnesses if k.startswith(prefix)))
    for key in sorted(samples):
        i = image.names.index(key)
        for offset,value in ((image.sec['.gnu.version'][4]+2*i,0x8002),
                             (image.sec['.gnu.version'][4]+2*i,3),
                             (image.ds[4]+16*i+12,0x1100),
                             (image.ds[4]+16*i+12,0x2102)):
            data = bytearray(image.b)
            struct.pack_into('>H',data,offset,value)
            yes,no = ops['inventory'](type(image)(bytes(data)),provider=provider)
            check(key not in yes and key in no,'accepted incompatible helper type')
    for offset in (image.ss[4]+image.t.index(b'UDK_3_0_0\0'), image.sec['.gnu.version_d'][4]+19):
        data = bytearray(image.b)
        data[offset] ^= 1
        try:
            ops['udk_definition'](type(image)(bytes(data)),provider)
        except ValueError:
            continue
        raise ValueError('accepted changed UNO version definition')
    print('validated later UNO type definitions',len(extra),'desktop matches',len(extra & allowed.keys()))


def check_strings(image, allowed):
    for j, (_, info, addend) in enumerate(struct.iter_unpack('>III', image.bytes('.rela.dyn'))):
        i = info >> 8
        key = image.names[i]
        if key not in ops['empty_strings'] or key not in allowed or addend or info&255 not in (3,20):
            continue
        offset = image.sec['.rodata'][4]+image.sy[i][1]-image.sec['.rodata'][3]
        # Mutate the flag, length, terminator and symbol extent independently.
        for pos in (offset, offset+4, offset+8, image.ds[4]+16*i+8):
            data = bytearray(image.b)
            data[pos+3] ^= 1
            eligible, blocked = ops['inventory'](type(image)(bytes(data)), strings=True)
            check(key in blocked and key not in eligible, 'accepted changed empty string')
        data = bytearray(image.b)
        struct.pack_into('>I',data,image.sec['.rela.dyn'][4]+j*12+8,4)
        bad = type(image)(bytes(data))
        original = list(ops['addr']['slots'](image,{key:allowed[key]},shared_classes=True))
        changed = list(ops['addr']['slots'](bad,{key:allowed[key]},shared_classes=True))
        check(len(changed)+1 == len(original), 'accepted interior empty string pointer')
        return
    raise ValueError('missing empty string test')


def check_sequence(image, allowed, *, module=False):
    # Exercise a real relocation after the class inventory has selected it.
    # Ordinary class data can also have absolute references. A writable
    # sequence cache is deliberately narrower and allows GOT entries only.
    for j,(_,info,_) in enumerate(struct.iter_unpack('>III', image.bytes('.rela.dyn'))):
        index = info >> 8
        name = image.names[index]
        if name not in allowed or not ops['addr']['sequence_type'](name) or info&255 != 20:
            continue
        def changed(pos, value):
            content = bytearray(image.b)
            struct.pack_into('>I', content, pos, value)
            return type(image)(bytes(content))

        pos = image.ds[4] + index*16
        for obj in (changed(pos+8, 8), changed(pos+4, image.sy[index][1]+1),
                    changed(pos+4, image.sec['.got'][3])):
            eligible, blocked = ops['inventory'](obj)
            check(name in blocked and name not in eligible, 'invalid sequence type storage')

        rela = image.sec['.rela.dyn'][4]+12*j
        for obj in (changed(rela+4, (index << 8) | 3), changed(rela+8, 4)):
            check(not list(ops['addr']['slots'](obj, {name:allowed[name]},
                                               shared_classes=not module, module_objects=module)),
                  'accepted non-GOT or offset sequence address')
        return
    raise ValueError('missing sequence type test')


def check_pointers(image, allowed):
    # Exercise changed addends, symbol binding, destination and seed on
    # a real editor. The desktop GOT must still go through the loader.
    data, _, length = image.sec['.data'][3:6]
    writes = {v for v,_,_ in struct.iter_unpack('>III', image.bytes('.rela.dyn'))}
    outside = next(v for v in range(data,data+length,4) if v not in writes)
    names = set()
    for j,(v,info,_) in enumerate(struct.iter_unpack('>III', image.bytes('.rela.dyn'))):
        index = info >> 8
        name = image.names[index]
        if name not in ops['tables'] or name in names:
            continue
        names.add(name)
        rela = image.sec['.rela.dyn'][4] + j*12
        start, off, _ = image.sec['.data.rel.ro'][3:6]
        def refuse(pos, value, reason):
            b = bytearray(image.b)
            struct.pack_into('>I', b, pos, value)
            bad = type(image)(bytes(b))
            audit['reject'](lambda: list(ops['addr']['slots'](
                bad, {name:allowed[name]}, shared_classes=True)), reason)
        for value in (0,4,12):
            refuse(rela+8, value, 'unexpected class pointer')
        refuse(rela+4, index<<8 | 20, 'unexpected class pointer')
        refuse(image.ds[4]+16*index+12, 0x21000000, 'unexpected class pointer')
        refuse(image.ds[4]+16*index+12, 0x11030000, 'unexpected class pointer')
        refuse(rela, outside, 'unexpected address seed')
        refuse(off+v-start, 1, 'unexpected address seed')
    check(names == ops['tables'], 'untested class pointer')


def check_runtime(exe, program):
    # Change the first offset-to-top field without changing the symbol,
    # its size or its visibility. The matched ABI check must reject it.
    abi = ops['abi']
    key = abi['base']
    table = b'_ZTV'+key
    value = exe.sy[exe.names.index(table)][1]
    addr, pos = exe.sec['.data.rel.ro'][3:5]
    runtime = stage['Elf']((program/'libstdc++.so.6').read_bytes())
    damaged = audit['flip'](exe,pos+value-addr)
    audit['reject'](lambda: abi['verify_tables'](damaged,runtime),
                    str(('wrong type dispatch',key)))


def invalid(old, new, exe, offset, i, excluded):
    verify, reject, flip = (audit[k] for k in ('verify','reject','flip'))
    for label, damaged, blocked in (
            ('wrong desktop address', flip(new,offset), excluded),
            ('unrelated image change', flip(new,new.sec['.text'][4]), excluded),
            ('ineligible symbol or relocation',new,excluded | {old.names[i]})):
        reject(lambda: verify(old,damaged,exe,blocked,shared_classes=True),label)
    key = old.names[i]
    for field, mask in ((12,0x30), (13,3)):
        # STB_WEAK to STB_GLOBAL, then default to protected visibility.
        b = bytearray(old.b)
        b[old.ds[4]+16*i+field] ^= mask
        if key in ops['tables']:
            damaged = type(old)(bytes(b))
            reject(lambda: verify(damaged,new,exe,excluded,shared_classes=True),
                   'wrong runtime table import')
            continue
        eligible, blocked = ops['inventory'](type(old)(bytes(b)))
        check(key in blocked and key not in eligible, 'accepted incompatible class')
    data = bytearray(old.b)
    struct.pack_into('>I',data,old.sec['.dynamic'][4],16)
    reject(lambda: ops['ordinary'](type(old)(bytes(data))), 'nonstandard lookup scope')


def model(program, *, desktop=None):
    _, funcs = ops['calls']['inventory'](program)
    exe = desktop if desktop is not None else ops['addr']['Executable']((program/main).read_bytes())
    costs = {}
    for name in stage['apps']:
        image = stage['Elf']((program/name).read_bytes())
        refs = bound['streams'](image,funcs)
        for reverse in (False,True):
            for key,values in bound['aligned'](exe,image,refs,reverse):
                costs[name,*key] = values
    return costs


def compare(a,b,*,unchanged=False):
    compare_models(model(a),model(b),unchanged=unchanged)


def compare_models(before,after,*,unchanged=False):
    check(before.keys()==after.keys(), 'different lookup models')
    outcomes = Counter()
    for key,old in before.items():
        new = after[key]
        for cap,x,y in zip(bound['caps'],old,new,strict=True):
            outcomes['fewer' if y < x else 'more' if y > x else 'unchanged'] += 1
            check(y <= x, ('lookup cost regression',key,cap,x,y))
        if key[-2:] == ('eager','desktop-first'):
            print(*key,old,new)
    print('modeled lookup misses',dict(outcomes))
    check(sum(outcomes.values()) == 630, 'incomplete aligned lookup models')
    if unchanged:
        check(not outcomes['fewer'], 'changed editor lookup costs')
    else:
        check(outcomes['fewer'], 'no lookup cost improvement')


def restore_symbols(before, after):
    # Infer the inverse from the two symbol directories, independently
    # of the order used by the placement pass. Only globals may move.
    first = before.ds[7]
    check(first == after.ds[7] and before.names[:first] == after.names[:first],
          'changed local symbols')
    indexes = {name:i for i,name in enumerate(after.names) if i >= first}
    check(len(indexes) == len(after.names)-first and
          set(before.names[first:]) == indexes.keys(), 'ambiguous editor symbols')
    order = list(range(first)) + [indexes[key] for key in before.names[first:]]
    return bound['lookup']['permute'](after,order)[0]


def restore_names(before, after):
    # Undo only the string pool and st_name fields. Leave every other
    # byte, including symbol attributes, to the inverse relocation check.
    check(before.ds == after.ds and before.ss == after.ss and
          before.names == after.names, 'desktop symbol identity')
    check(Counter(before.t.split(b'\0')) == Counter(after.t.split(b'\0')),
          'desktop string pool contents')
    check(before.pinned() == after.pinned(), 'non-symbol consumers')
    for i in before.pinned():
        check(before.t[i:before.t.index(0,i)] == after.t[i:after.t.index(0,i)],
              'moved dependency or version string')
    data = bytearray(after.b)
    data[before.ss[4]:before.ss[4]+len(before.t)] = before.t
    for i,sym in enumerate(before.sy):
        struct.pack_into('>I',data,before.ds[4]+16*i,sym[0])
    return type(before)(bytes(data))


def check_dependencies(tree, sdk, clients):
    # Walk each new client's DT_NEEDED graph forward to an original
    # service with a mandatory desktop import still present after binding.
    program = tree/'libreoffice/program'
    modules, _ = ops['calls']['inventory'](program)
    tools, _ = ops['services']['utilities'](tree,program)
    roots = set()
    for name, image, _, _, targets, _, keep, rows in ops['services']['plan'](tree,sdk):
        ops['services']['check_import'](image,targets,keep,rows)
        roots.add(name)
    indirect = clients - roots - set(modules)
    check(indirect and clients.isdisjoint(tools), 'missing or standalone service client')
    edges = {}
    for name in sorted(indirect):
        image = stage['Elf']((program/name).read_bytes())
        entries = list(struct.iter_unpack('>II',image.bytes('.dynamic')))
        edges[name] = {image.t[v:].split(b'\0',1)[0].decode('ascii')
                       for tag,v in entries if tag == 1}
        check(ops['mandatory'](image) == edges[name], 'required edge mismatch')
        offset = image.sec['.dynamic'][4] + 8*next(i for i,(tag,_) in enumerate(entries) if tag==1)
        for tag in (0x6ffffdfd, 0x7fffffff):
            bad = bytearray(image.b)
            struct.pack_into('>I',bad,offset,tag)
            try:
                ops['mandatory'](stage['Elf'](bytes(bad)))
            except ValueError:
                continue
            raise ValueError('accepted conditional edge')
    for name in indirect:
        pending, seen = [name], set()
        while pending:
            current = pending.pop()
            if current in roots:
                break
            seen.add(current)
            pending.extend((edges[current] & clients) - seen - set(modules))
        else:
            raise ValueError(('no mandatory desktop path',name))
    print('verified indirect desktop clients',sorted(indirect))


def verify(control, candidate, *sdk, service_reads=None, desktop_records=False, final=None):
    manifest = ops['addr']['audit']['manifest']
    a,b = map(manifest,(control,candidate))
    check(a.keys() == b.keys() and all(a[k][1] == b[k][1] for k in a),
          'changed package membership or mode')
    root = Path('libreoffice/program')
    old, new = [p/'tree'/root for p in (control,candidate)]
    for program in (old,new):
        stage['verify'](program)
    _, clients, exe, excluded, allowed = ops['select'](control/'tree',sdk)
    check_dependencies(candidate/'tree',sdk,clients)
    check_runtime(exe,old)
    check_helper(old,allowed)
    check_locals(old,allowed)
    _, funcs = ops['calls']['inventory'](old)
    desktop = ops['addr']['Executable']((new/main).read_bytes())
    changes = {k for k in a if a[k] != b[k]}
    check(changes <= {root/n for n in clients | {main}} and
          all(root/n in changes for n in (main,*stage['apps'])), 'wrong class clients')
    totals = Counter()
    for name in sorted(clients | {main}):
        cls = ops['addr']['Executable'] if name == main else stage['Elf']
        x = cls((old/name).read_bytes())
        rows = list(ops['addr']['slots'](x,allowed,shared_classes=True))
        check(bool(rows) == (root/name in changes), 'incomplete class pass')
        if not rows:
            continue
        y = cls((new/name).read_bytes())
        if name in (main, *stage['apps']):
            original = y if name == main and not desktop_records else restore_symbols(x,y)
            placed = restore_names(x,original)
            expected = (ops['desktop_names'](new,placed,funcs,service_reads,desktop_records,sdk=sdk) if name == main else
                        ops['editor_names'](placed,desktop,funcs))
            check(expected.b == y.b, 'desktop or editor lookup placement drift')
            y = placed
        count,offset,i = audit['verify'](x,y,exe,excluded,shared_classes=True)
        details = targets(x,y,exe,allowed)
        check(count == len(rows) == sum(details.values()), 'class count mismatch')
        invalid(x,y,exe,offset,i,excluded)
        if name in (*stage['apps'], main):
            check_sequence(x,allowed)
        if name in stage['apps']:
            check_pointers(x,allowed)
            if details["empty strings"]:
                check_strings(x,allowed)
        totals.update(details)
        writes = audit['core']['writes']
        print(name,len(x.now),len(y.now),writes(x),writes(y),dict(details))
    check(totals['address points'] > 0, 'untested class dispatch')
    check(totals['sequence'] > 0, 'untested sequence type references')
    print('verified',len(changes),'images',dict(totals))
    baseline = model(old)
    compare_models(baseline,model(new))
    if final is not None:
        # Preserve the intermediate gate. Independently verify the
        # module-relative writes, then price what actually ships.
        runpy.run_path(str(here/'check-local-classes251.py'))['compare'](candidate,final,*sdk)
        program = final/'tree'/root
        stage['verify'](program)
        compare_models(baseline,model(program))
        if desktop_records:
            names = runpy.run_path(str(here/'desktop-names251.py'))
            expected = names['installed_lookups'](desktop,new,sdk)
            actual = names['client_lookups'](desktop,program)
            check(expected == actual, 'installed lookup groups differ from placement inputs')
            print('verified installed desktop lookup groups',len(actual))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--service-reads',type=Path)
    parser.add_argument('--final',type=Path)
    parser.add_argument('--desktop-records',action='store_true')
    parser.add_argument('paths',nargs='+',type=Path)
    args = parser.parse_args()
    verify(*args.paths,service_reads=args.service_reads,desktop_records=args.desktop_records,final=args.final)
