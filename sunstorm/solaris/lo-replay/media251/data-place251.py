"""Guard permutations of linked constant and dispatch table inputs on SS2."""
from bisect import bisect_right
from collections import Counter
from pathlib import Path
import re
import runpy
import struct
import sys

here = Path(__file__).resolve().parent
calls = runpy.run_path(str(here/'window-place251.py'))
writes = runpy.run_path(str(here/'cluster-writes251.py'))
ops, check = calls['ops'], calls['check']
kinds = ('.rodata', '.data.rel.ro')


def split(source, section):
    header = section+' : {\n'
    first, rest = source.split(header)
    rows, end = rest.split('\n}',1)
    keys = [line.strip() for line in rows.splitlines()]
    check(keys and len(keys) == len(set(keys)) and
          all(k.endswith(')') and '('+section in k for k in keys), 'unsafe input list')
    return first+header, keys, '\n}'+end


def change(source, section, keys):
    head, old, end = split(source, section)
    check(Counter(keys) == Counter(old), 'changed link inputs')
    return head+'\n'.join('  '+k for k in keys)+end


def live(exe, link, script, section):
    # Read the explicit selectors only. ld prints a selector even if the
    # corresponding COMDAT was discarded. Ignore the following wildcard
    # inputs, including pooled strings with overlapping map addresses.
    _, keys, _ = split(script, section)
    known = set(keys)
    low,_,length = exe.sec[section][3:6]
    cursor = low
    started = False
    seen, result = [], {}
    key = label = None
    with link.open() as stream:
        for line in stream:
            if not started:
                if line.startswith(section+' '):
                    check([int(i,16) for i in line.split()[1:3]] == [low,length],
                          'wrong data map')
                    started = True
                continue
            if line.startswith(' *('):
                break
            if line.strip() in known:
                key = line.strip()
                seen.append(key)
                continue
            if line.startswith(' *fill*'):
                pos, size = (int(i,16) for i in line.split()[1:])
                check(pos == cursor and 0 < size < 8, 'unexpected padding')
                cursor += size
                continue
            if line.startswith(' .'):
                label = line.split()[0]
                line = line[1+len(label):]
            fields = line.split()
            if len(fields)!=3 or not all(f.startswith('0x') for f in fields[:2]):
                continue
            pos, length = [int(v,16) for v in fields[:2]]
            check(key and key == writes['selector']((fields[2],label))
                  and pos == cursor and length > 0, ('unexpected data input',key,line))
            result[key] = (pos,length)
            cursor += length
            key = label = None
    check(seen == keys and result and cursor <= low+exe.sec[section][5],
          'missing explicit contributions')
    return result


def groups(exe, link, script, section):
    live_rows = live(exe,link,script,section)
    _, keys, _ = split(script, section)
    # Do not move external relocation targets. Start on a full alignment
    # boundary and preserve the exact bytes up to the next boundary.
    low, _, size = exe.sec[section][3:6]
    floor = low
    if section == '.data.rel.ro':
        floor = max(addr+4 for addr,_,_ in struct.iter_unpack('>III',exe.bytes('.rela.dyn'))
                    if low <= addr < low+size)
    pos = low
    cuts = []
    for i,key in enumerate(keys):
        if key in live_rows:
            start,n = live_rows[key]
            if start == pos and not pos%8 and pos >= floor:
                cuts.append((i,start))
            pos = start+n
    check(len(cuts)>1, 'missing aligned contributions')
    # Leave the tail and its alignment into the wildcard inputs untouched.
    return keys[:cuts[0][0]], [(a,b-a,keys[i:j]) for (i,a),(j,b) in
                              zip(cuts,cuts[1:])], keys[cuts[-1][0]:]


def permutation(exe, link, source, changed):
    spans = []
    rebuilt = source
    for section in kinds:
        head, rows, tail = groups(exe,link,source,section)
        _, keys, _ = split(changed,section)
        rank = {key:i for i,key in enumerate(keys)}
        dest = rows[0][0]
        ordered = []
        for addr,n,part in sorted(rows,key=lambda item:rank[item[2][0]]):
            ordered.extend(part)
            spans.append((addr,addr+n,dest))
            dest += n
        rebuilt = change(rebuilt,section,head+ordered+tail)
    check(rebuilt == changed, 'non-permutation or broken alignment group')
    return sorted(spans)


def prepare(control, trial, order):
    src = (control/'order.ld').read_text()
    def local(text):
        return text.replace(str(control)+'/', str(trial)+'/')
    check(local(src) == (trial/'order.ld').read_text(), 'wrong text control')
    exe = ops['Executable']((control/'soffice.bin').read_bytes())
    target = order.read_text()
    permutation(exe,control/'exec.map',src,target)
    (trial/'order.ld').write_text(local(target))


def strings(exe, link):
    # GNU ld emits the merged pool once at the first live input. Later
    # map rows report overlapping input lengths and cannot bound the pool.
    active = False
    with link.open() as stream:
        for line in stream:
            if line.startswith('.rodata '):
                active = True
            elif active and line.startswith('.'):
                break
            elif active and line.strip() == '.rodata.str1.8':
                addr,size,owner = next(stream).split()
                check(owner.endswith('/entry.o') and '(size before relaxing)' in next(stream),
                      'unexpected first merged input')
                break
        else:
            raise ValueError('missing merged strings')
    base,n = int(addr,16),int(size,16)
    head,off,length = exe.sec['.rodata'][3:6]
    check(head <= base < base+n <= head+length and base%8==0, 'merged pool bounds')
    pos = off+base-head
    return base, exe.b[pos:pos+n]


def records(pool):
    # Include the zero padding with its preceding string. The last record
    # has no trailing alignment and must remain in its original location.
    parts = []
    cursor = 0
    while cursor < len(pool):
        stop = pool.index(0,cursor)+1
        end = min((stop+7)&~7,len(pool))
        check(stop>cursor+1 and not any(pool[stop:end]), 'unexpected string alignment')
        parts.append((cursor,pool[cursor:end]))
        cursor = end
    check(len(parts)>1 and len(dict((s,i) for i,s in parts)) == len(parts),
          'duplicate pooled records')
    return parts


def pool_spans(exe,link,path):
    base, pool = strings(exe,link)
    before = records(pool)
    after = records(path.read_bytes())
    locations = {value:base+pos for pos,value in after}
    check(before[-1]==after[-1] and locations.keys()=={s for i,s in before},
          'changed pooled string inventory')
    return [(base+i,base+i+len(s),locations[s]) for i,s in before]


def verify(control, trial, proof_path, pool=None):
    old, new = [ops['Executable']((d/'soffice.bin').read_bytes()) for d in (control,trial)]
    original, trial_order = [(d/'order.ld').read_text() for d in (control,trial)]
    adjusted = trial_order.replace(str(trial)+'/',str(control)+'/')
    spans = permutation(old, control/'exec.map',original,adjusted)
    if pool:
        spans.extend(pool_spans(old,control/'exec.map',pool))
        spans.sort()
        check(all(b <= c for (_,b,_),(c,_,_) in zip(spans,spans[1:])), 'pool overlap')
    moved = relocation_map(spans)
    for file in ('entry.o','bind.o','body','libsofficeapp.so'):
        check((control/file).read_bytes() == (trial/file).read_bytes(),file)
    check(old.sec == new.sec, 'ELF extents changed')
    check(old.names == new.names, 'dynamic name order changed')
    check(ops['targets'](old) == ops['targets'](new), 'function addresses changed')
    for name in kinds:
        before = live(old,control/'exec.map',original,name)
        after = live(new,trial/'exec.map',trial_order,name)
        check({key:(moved(a),n) for key,(a,n) in before.items()} == after,
              'unexpected linked placement')
    verify_bytes(old,new,proof_path,spans)


def relocation_map(spans):
    starts = [a for a,_,_ in spans]
    def moved(value):
        i = bisect_right(starts,value)-1
        if i < 0 or value >= spans[i][1]:
            return value
        return value-starts[i]+spans[i][2]

    return moved


def verify_proof(old,proof):
    for name,h in old.sec.items():
        if h[2]&2 and h[1] != 8 and name != '.dynsym':
            check(proof.sec[name][3:6] == h[3:6], ('different layout',name))
            check(old.bytes(name) == proof.bytes(name), ('different control',name))
    def symbols(image):
        keys = list(image.sec)
        return [(*sym[:-1],keys[sym[-1]] if sym[-1] < len(keys) else sym[-1])
                for sym in image.sy]
    control_symbols = symbols(proof)
    for i,name in enumerate(proof.names):
        if name == b'_edata' and control_symbols[i][-1] == '.tm_clone_table':
            # Stripping drops the empty trailing section at the end of .data.
            addr = old.sec['.data'][3]+old.sec['.data'][5]
            check(proof.sec['.tm_clone_table'][3:6:2] == (addr,0)
                  and control_symbols[i][1] == addr, 'unexpected end of data')
            control_symbols[i] = (*control_symbols[i][:-1],'.data')
    check(control_symbols == symbols(old), 'different relocation control')


def verify_bytes(old,new,proof_path,spans):
    moved = relocation_map(spans)
    # Reconstruct the expected file from the old link. Only assigned
    # bytes can move. Fixed pointers must follow their original object.
    expected = bytearray(old.b)
    for a,b,c in spans:
        if a == c:
            continue
        h = old.sec['.rodata' if a < old.sec['.data.rel.ro'][3] else '.data.rel.ro']
        delta = h[4]-h[3]
        expected[c+delta:c+delta+b-a] = old.b[a+delta:b+delta]
    changes = Counter()
    # Use an unstripped link with --emit-relocs as an independent index.
    # Its loadable bytes must match the control. Extra section headers
    # renumber st_shndx in .dynsym, so compare those by section name.
    proof = ops['Executable'](proof_path.read_bytes())
    verify_proof(old,proof)
    names = proof.bytes('.strtab')
    syms = list(struct.iter_unpack('>IIIBBH', proof.bytes('.symtab')))
    got, = [v for p,v,_,_,_,_ in syms if names.startswith(b'_GLOBAL_OFFSET_TABLE_\0',p)]
    sections = list(proof.sec)
    relevant = {sections.index(k) for k in kinds}
    for name in ('.text','.data.rel.ro','.data'):
        h = old.sec[name]
        reloc = '.rela'+name
        check(proof.sec[reloc][6:8] == (sections.index('.symtab'),sections.index(name)),
              'wrong relocation input')
        for site,info,add in struct.iter_unpack('>IIi', proof.bytes(reloc)):
            _,base,_,attr,_,sh = syms[info>>8]
            if sh not in relevant:
                continue
            target = base+add
            updated = moved(target) if attr&15 == 3 else moved(base)+add
            if target == updated:
                continue
            where = moved(site) + h[4] - h[3]
            word = old.word(site+h[4]-h[3])
            kind = info&255
            if name == '.text':
                # SPARC GOTDATA_OP: sethi and xor form a signed offset
                # from the actual GOT anchor. The add itself is unchanged.
                if kind == 84:
                    continue
                check(kind in (82,83), ('unexpected instruction relocation',kind))
                mask = 0x3fffff if kind == 82 else 0x1fff
                def encode(address):
                    diff = address-got
                    check(-(1<<31) <= diff < 0, 'expected data below GOT')
                    return (~diff >> 10) if kind == 82 else (0x1c00 | (diff&1023))
                check(word&mask == encode(target), ('wrong original reference',hex(site),
                      hex(word),hex(target),hex(encode(target))))
                value = (word&~mask) | encode(updated)
            else:
                check(kind == 3 and word == target, ('unexpected pointer',hex(site),kind))
                value = updated
            struct.pack_into('>I',expected,where,value)
            changes[name] += 1
    # GOT entries are absolute pointers. They are generated by ld and
    # have no corresponding input relocation section.
    _,off,n = old.sec['.got'][3:6]
    for i in range(off,off+n,4):
        value = old.word(i)
        if moved(value) != value:
            struct.pack_into('>I',expected,i,moved(value))
            changes['.got'] += 1
    for i,(_,value,_,_,_,sh) in enumerate(old.sy):
        if sh and moved(value) != value:
            # _etext denotes the end of .fini, which coincides with
            # the first byte of .rodata. Its address must stay fixed.
            if old.names[i] == b'_etext':
                check(list(old.sec)[sh] == '.fini' and value == old.sec['.rodata'][3],
                      'unexpected end of text')
                continue
            check(list(old.sec)[sh] in kinds, 'non-data symbol moved')
            struct.pack_into('>I',expected,old.ds[4]+16*i+4,moved(value))
            changes['.dynsym'] += 1
    if expected != new.b:
        for name,h in old.sec.items():
            if h[1]==8:
                continue
            a, n = h[4:6]
            offsets = [i for i in range(a,a+n) if expected[i] != new.b[i]]
            if offsets:
                print(name,len(offsets),'unexpected bytes',hex(offsets[0]))
        raise ValueError('unexpected linked contents')
    print(len(spans),'groups,',sum(a!=c for a,b,c in spans),'moved, pointers',dict(changes))


if __name__ == '__main__':
    {'prepare':prepare,'verify':verify}[sys.argv[1]](*map(Path,sys.argv[2:]))
