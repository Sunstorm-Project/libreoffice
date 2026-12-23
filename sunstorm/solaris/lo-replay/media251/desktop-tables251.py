# SPDX-License-Identifier: MPL-2.0
"""Cluster the desktop constants and tables left to ld's default placement.

Use historical word reads only as placement hints. Never copy data or
addresses from another build. Verify the actual linked contributions.
"""
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path
import re
import runpy
import sys

here = Path(__file__).resolve().parent
desktop = runpy.run_path(str(here/'desktop-windows251.py'))
words = runpy.run_path(str(here.parent/'ss2-16/desktop-words251.py'))
data = runpy.run_path(str(here/'data-place251.py'))
check, model = desktop['check'], desktop['model']
kinds = data['kinds']


def contributions(link, exe):
    """Extract complete individual inputs. Exclude the merged string and constant pools."""
    section = None
    found = set()
    wildcard = False
    part = None
    with link.open(errors='replace') as stream:
        for row in stream:
            if row.startswith('.'):
                section = row.split()[0]
                wildcard = False
                part = None
                if section in kinds:
                    lo, _, size = exe.sec[section][3:6]
                    check(section not in found and
                          [int(x,16) for x in row.split()[1:3]] == [lo,size],
                          'wrong section in data map')
                    found.add(section)
                    cursor = lo
                continue
            if section not in kinds:
                continue
            if row.startswith(' *('):
                wildcard = True
            if row.startswith(' .'):
                part = row.split()[0]
                row = row[1+len(part):]
            if not part or not row.strip():
                continue
            fields = row.split()
            check(len(fields) == 3 and all(x.startswith('0x') for x in fields[:2]),
                  'bad map contribution')
            start, length = [int(x,16) for x in fields[:2]]
            if (length and part.startswith(section)
                    and not re.search(r'\.(str\d+\.\d+|cst\d+)$',part)):
                check(cursor <= start < start+length <= lo+size, 'invalid or overlapping data '+part)
                cursor = start+length
                obj = re.sub(r'\(([^)]+)\)$', r':\1', fields[2])
                yield section, obj, part, start, length, wildcard
            part = None
    check(found == set(kinds) and not part, 'incomplete data map')


def identity(row):
    _, obj, part, _, size, _ = row
    return Path(obj).name, part, size


def history(directory, link):
    exe, groups = words['read'](directory/'soffice.bin',directory)
    old = list(contributions(link,exe))
    counts = Counter(map(identity,old))
    seen = defaultdict(int)
    phases = defaultdict(int)
    for j,(phase,keys) in enumerate(groups):
        bit = 1 << j
        phases[phase] |= bit
        for addr in keys:
            seen[addr] |= bit
    positions = sorted(seen)
    hits = {}
    for row in old:
        key = identity(row)
        if counts[key] != 1:
            continue
        # A first read refers to a four-byte word. Keep only full words
        # inside the original input, excluding ambiguous boundary bytes.
        start, size = row[3:5]
        first = bisect_left(positions,start)
        last = bisect_left(positions,start+size-3)
        if last > first:
            hits[key] = {a-start:seen[a] for a in positions[first:last]}
    return hits,phases


def inventory(root, mode):
    link = root/'linked'
    names, extra = desktop['portable'](link,root/'desktop/profile')
    for item in extra:
        names[item] = 'runtime/'+Path(item).name
    exe = data['ops']['Executable']((link/mode/'soffice.bin').read_bytes())
    rows = list(contributions(link/mode/'exec.map',exe))
    counts = Counter(map(identity,rows))
    result = {k:{} for k in kinds}
    for row in rows:
        section,obj,part,start,size,wild = row
        file,sep,member = obj.partition(':')
        if file not in names:
            continue
        key = names[file]+sep+member+'('+part+')'
        check(key not in result[section], 'duplicate input '+key)
        result[section][key] = start,size,wild,identity(row) if counts[identity(row)] == 1 else None
    return result


def plan(rows, hits, phases):
    # Do not insert selectors before the existing relocation cluster or
    # disturb the positions of the earlier explicitly ordered inputs.
    active = {k:hits[i] for k,(_,n,wild,i) in rows.items()
              if wild and n <= 4096 and i in hits and k.startswith('objects/')}
    check(active, 'no matching default data')
    keys = list(active)
    blocks = dict(enumerate(active.values()))
    activity = defaultdict(int)
    inputs = []
    for j,k in enumerate(keys):
        check(desktop['inputs']['selector'].fullmatch('  '+k)
              and not re.search(r'[*?\[\]]',k), 'unsafe selector')
        for mask in blocks[j].values():
            activity[j] |= mask
        inputs.append((0,(rows[k][1]+7)//8*8,None,None))
    # Use conservative eight-byte rounding only to rank proposals.
    # Verification scores the actual offsets reported by the linker.
    best = None
    for tag,order in model['candidates'](inputs,activity,phases):
        check(sorted(order) == list(range(len(keys))), 'invalid data permutation')
        pages = model['pages'](inputs,order,blocks,phases)
        score = sum(k[1]*v[0] for k,v in pages.items())
        if best is None or score < best[0]:
            best = score,tag,order
    print(len(keys),'inputs,',sum(rows[k][1] for k in keys),'bytes,',best[1])
    return [keys[j] for j in best[2]]


def extend(script, section, keys):
    head, old, tail = data['split'](script,section)
    check(len(keys) == len(set(keys)-set(old)), 'duplicate selector')
    return head+'\n'.join('  '+k for k in old+keys)+tail


def arrange(directory, oldmap, root, output):
    hits,phases = history(directory,oldmap)
    script = (root/'desktop/profile/order.ld').read_text()
    for section,rows in inventory(root,'trial').items():
        print(section)
        script = extend(script,section,plan(rows,hits,phases))
    with output.open('x') as stream:
        stream.write(script)


def score(rows, hits, phases):
    # Keep the real page boundaries, including gaps between inputs.
    blocks = {0:{}}
    for pos,size,_,key in rows.values():
        if key in hits:
            for offset,mask in hits[key].items():
                check(offset+4 <= size and pos+offset not in blocks[0], 'bad input overlap')
                blocks[0][pos+offset] = mask
    return model['pages']([(0,0,None,None)],[0],blocks,phases)


def compare(old, new, selected, hits, phases):
    check(old.keys() == new.keys(), 'changed contribution set')
    added = set(selected)
    check([k for k in new if k in added] == selected, 'missing or reordered input')
    check([k for k in old if k not in added] == [k for k in new if k not in added],
          'unrelated contribution order changed')
    for name,(pos,size,wild,key) in old.items():
        loc,n,default,match = new[name]
        check((size,key) == (n,match) and default == (wild and name not in added)
              and (wild or pos == loc), 'changed fixed input '+name)
    a,b = (score(items,hits,phases) for items in (old,new))
    for app in a:
        print(app,a[app],b[app],flush=True)
    check(all(x[0] < a[k][0] and all(i <= j for i,j in zip(x,a[k],strict=True))
              and x[3] and x[4] for k,x in b.items()), 'data placement regression')


def contract(root, mode, rows):
    # Match every dynamic definition to its original input and offset, or
    # to its ELF section for data outside the ordered regions. Functions
    # retain their absolute addresses, including aliases and weak symbols.
    ops = data['ops']
    image = ops['Executable']((root/'linked'/mode/'soffice.bin').read_bytes())
    names = list(image.sec)
    anchors = {b'_GLOBAL_OFFSET_TABLE_':'.got', b'_DYNAMIC':'.dynamic',
               b'_PROCEDURE_LINKAGE_TABLE_':'.plt'}
    symbols = Counter()
    keys = {s:list(rows[s]) for s in kinds}
    starts = {s:[v[0] for v in rows[s].values()] for s in kinds}
    for j,(_,v,n,info,other,sh) in enumerate(image.sy):
        name = image.names[j]
        section = anchors[name] if sh == 0xfff1 else names[sh]
        loc = v
        if section in kinds:
            ix = bisect_left(starts[section],v+1)-1
            check(ix >= 0, 'symbol before input')
            key = keys[section][ix]
            addr,size,_,_ = rows[section][key]
            check(addr <= v and v+n <= addr+size, ('unmatched data symbol',name,v))
            loc = key,v-addr
        elif sh == 0 and v:
            # SPARC undefined functions can point at a procedure linkage
            # slot. Require the identical slot when the table itself moves.
            base,_,size = image.sec['.plt'][3:6]
            check(info & 15 == 2 and base <= v < base+size, 'unexpected import value')
            loc = '.plt',v-base
        elif section and section != '.text':
            loc -= image.sec[section][3]
        symbols[name,section,sh,n,info,other,ops['version'](image,j),loc] += 1
    return (symbols,image.word(24),image.sec['.text'][3:6],
            image.bytes('.ctors'),image.bytes('.dtors'))


def verify(directory, oldmap, root, result):
    hits,phases = history(directory,oldmap)
    script = (root/'desktop/profile/order.ld').read_text()
    chosen = {}
    for name in ('body','visibility.map','main.o','pool.bin'):
        check((root/'desktop/profile'/name).read_bytes() ==
              (result/'desktop/profile'/name).read_bytes(), 'different profile inputs')
    for mode in ('trial','control'):
        before,after = [inventory(p,mode) for p in (root,result)]
        for section in kinds:
            print(mode,section)
            if mode == 'trial':
                chosen[section] = plan(before[section],hits,phases)
                script = extend(script,section,chosen[section])
            compare(before[section],after[section],chosen[section],hits,phases)
        check(contract(root,mode,before) == contract(result,mode,after),
              'changed exports, entry point, text bounds or startup order')
    check(script == (result/'desktop/profile/order.ld').read_text(), 'wrong data order')


if __name__ == '__main__':
    cmd,*args = sys.argv[1:]
    {'arrange':arrange,'verify':verify}[cmd](*map(Path,args))
