# SPDX-License-Identifier: MPL-2.0
"""Group cold merged strings by the launch activity of their SPARC reference sites.

The traces include read-ahead. A fetched instruction or pointer need not have
been used. Train on opens only and evaluate reopens without reordering again.
"""
from bisect import bisect_right
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import json
import runpy
import subprocess
import struct
import sys

here = Path(__file__).resolve().parent
data = runpy.run_path(str(here/'data-place251.py'))
E, check = data['ops']['Executable'], data['check']
reads = runpy.run_path(str(here.parent/'ss2-16/startup-reuse251.py'))
apps = reads['apps']
grids = ((4096,0),(8192,0),(8192,4096))
sections = ('.text','.data.rel.ro','.data')


def references(exe, proof, seed):
    data['verify_proof'](exe,proof)
    ro = exe.sec['.rodata']
    start = exe.bytes('.rodata').find(seed)
    check(start>=0 and start%8==0 and exe.bytes('.rodata').count(seed)==1,'missing or ambiguous seed')
    base = ro[3]+start
    rows = data['records'](seed)
    keys = [base+x for x,_ in rows]
    names = list(proof.sec)
    symbols = list(struct.iter_unpack('>IIIBBH',proof.bytes('.symtab')))
    idx = names.index('.rodata')
    uses = defaultdict(set)
    for section in sections:
        name = '.rela'+section
        check(proof.sec[name][6:8]==(names.index('.symtab'),names.index(section)), 'relocation index')
        low,off,length = exe.sec[section][3:6]
        for site,info,add in struct.iter_unpack('>IIi',proof.bytes(name)):
            _,value,_,_,_,sh = symbols[info>>8]
            target = value+add
            if sh!=idx or not base<=target<base+len(seed):
                continue
            kind = info&255
            check(low<=site<low+length and site%4==0 and
                  (kind in (82,83,84) if section=='.text' else kind==3),'unexpected reference')
            uses[bisect_right(keys,target)-1].add((site-low+off)&~511)
    return ro[4]+start,rows,uses


def protect(ref, seed, rows):
    # Preserve the complete old hot prefix and pin revised spellings separately.
    old,groups = runpy.run_path(str(here.parent/'ss2-16/desktop-words251.py'))['read'](
        ref/'soffice.bin',ref)
    blob = old.bytes('.rodata')
    last = rows[-1][1]
    pos = blob.find(last)+len(last)-len(seed)
    check(pos>=0 and blob.count(last)==1,'wrong reference tail')
    previous = data['records'](blob[pos:pos+len(seed)])
    expected = {v for _,v in previous}
    current = {v for _,v in rows}
    revisions = ((b'form_v30',b'form_v33'),(b'sst251_ui_v2',b'sst251_ui_v4'),(b'popup_v4',b'popup_v6'),
                 (b'embedded_canvas_v2',b'embedded_canvas_v3'))
    changed = expected-current
    for a,b in revisions:
        changed = {word.replace(a,b) for word in changed}
    check(len(changed)==6 and changed==current-expected,'review revised pool literals')
    base = old.sec['.rodata'][3]+pos
    starts = [base+x for x,_ in previous]
    used = {previous[bisect_right(starts,w)-1][1] for _,words in groups for w in words
            if base<=w<base+len(seed)}
    pinned = [i for i,(_,v) in enumerate(rows) if v in used or v not in expected]
    check(len(used)==1376 and len(used-current)<=6,'unexpected reference coverage')
    return max(i for i in pinned if rows[i][1] in used)+1, set(pinned)


def measure(vm, stage, exe):
    for path,line in zip((stage/'SHA256SUMS',vm/'map.tsv'),
                         (vm/'provenance305.txt').read_text().splitlines()[:2],strict=True):
        check(sha256(path.read_bytes()).hexdigest()==line.split()[0],'capture mismatch')
    rel = 'libreoffice/program/soffice.bin'
    installed = E((stage/'tree'/rel).read_bytes())
    check(sha256(installed.b).hexdigest()+'  '+rel in (stage/'SHA256SUMS').read_text().splitlines(),
          'changed captured desktop')
    for n in (*sections,'.rodata'):
        check(installed.sec[n][3:6]==exe.sec[n][3:6] and installed.bytes(n)==exe.bytes(n),n)
    path = reads['traffic']['prefix']+rel
    return reads['measure'](vm/'map.tsv',vm,launch_only=True)[path]


def weights(uses, counts, mode):
    # A page housing multiple references is counted once per literal.
    return {i:tuple(sum(counts[app,mode,p] for p in sites)//512 for app in apps)
            for i,sites in uses.items()}


def order(rows, scores, first, pinned):
    # Keep revised strings and the final partial group fixed. Preserve
    # every boundary between runs, including the first bytes of the seed.
    def rank(i):
        values = scores.get(i,(0,0,0))
        return -sum(x>0 for x in values), -sum(values), tuple(-x for x in values)
    result = list(range(len(rows)))
    for stop in sorted((pinned | {len(rows)-1}) - set(range(first))):
        result[first:stop] = sorted(result[first:stop],key=rank)
        first = stop+1
    return result


def coverage(start, rows, ids, scores):
    pages = defaultdict(set)
    for i in ids:
        end = start+len(rows[i][1])
        for app,count in zip(apps,scores.get(i,(0,0,0)),strict=True):
            if not count:
                continue
            for size,shift in grids:
                for cutoff in (1,2,4,8):
                    if count>=cutoff:
                        pages[app,size,shift,cutoff].update(range((start+shift)//size,(end-1+shift)//size+1))
        start = end
    return Counter({key:len(v) for key,v in pages.items()})


def prepare(link, proof, pool, ref, vm, stage, out):
    exe = E(link.read_bytes())
    seed = pool.read_bytes()
    start,rows,uses = references(exe,E(proof.read_bytes()),seed)
    first,pinned = protect(ref,seed,rows)
    counts = measure(vm,stage,exe)
    training = weights(uses,counts,'open')
    ids = order(rows,training,first,pinned)
    print('records, referenced, protected prefix, reordered indices',len(rows),len(uses),first,
          sum(i!=j for i,j in enumerate(ids)))
    for mode in ('open','reopen'):
        scores = training if mode=='open' else weights(uses,counts,mode)
        old = coverage(start,rows,range(len(rows)),scores)
        new = coverage(start,rows,ids,scores)
        check(len(old)==len(new)==36,'incomplete launch activity')
        print(mode,'increased',new-old)
        for cutoff in (1,2,4,8):
            print(mode,cutoff,{a:(old[a,4096,0,cutoff],new[a,4096,0,cutoff]) for a in apps})
        check(not new-old and old!=new,'recheck string placement')
    blob = b''.join(rows[i][1] for i in ids)
    check(blob[:rows[first][0]]==seed[:rows[first][0]] and blob!=seed,'protected prefix')
    check(Counter(x for _,x in data['records'](blob))==Counter(x for _,x in rows),'pool inventory')
    with out.open('xb') as stream:
        stream.write(blob)


def verify(before, after, proof, pool, selected):
    old,new = (E(path.read_bytes()) for path in (before,after))
    seed,blob = (path.read_bytes() for path in (pool,selected))
    check(old.sec==new.sec and old.names==new.names and len(old.b)==len(new.b),
          'changed desktop layout')
    ro = old.bytes('.rodata')
    start = ro.find(seed)
    if start < 0:
        # Merged ELF strings can borrow a suffix from a new literal.
        # Identify the first displaced record before the worker exits.
        offset = ro.find(seed[:256])
        if offset >= 0 and ro.count(seed[:256]) == 1:
            for pos, word in data['records'](seed):
                if ro[offset+pos:offset+pos+len(word)] != word:
                    suffix = word.rstrip(b'\0')+b'\0'
                    where = ro.find(suffix)
                    host = ro[ro.rfind(b'\0',0,where)+1:where+len(suffix)] if where >= 0 else None
                    raise ValueError(('displaced pooled record',before.name,pos,word[:128],
                                      host[:160] if host else None))
        raise ValueError(('missing merged string pool',before.name))
    base = old.sec['.rodata'][3]+start
    check(base%8==0 and seed!=blob and ro.count(seed)==1 and len(seed)==len(blob),'seed bounds')
    rows = data['records'](seed)
    dest = data['records'](blob)
    targets = {v:base+x for x,v in dest}
    check(rows[-1]==dest[-1] and targets.keys()=={v for _,v in rows},'changed seed')
    spans = [(base+x,base+x+len(v),targets[v]) for x,v in rows]
    data['verify_bytes'](old,new,proof,spans)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def seal(inputs, scratch, receipt):
    # Only a complete verified pair may supply the hashes for replay.
    seed = scratch/'pool.bin'
    placed = scratch/'selected.bin'
    before, after = {}, {}
    for mode in ('control','trial'):
        link = inputs/mode/'soffice.bin'
        candidate = scratch/(mode+'.bin')
        proof = scratch/('proof' if mode=='trial' else 'control.proof')
        verify(link,candidate,proof,seed,placed)
        before[mode], after[mode] = digest(link),digest(candidate)
    original = {v:i for i,(_,v) in enumerate(data['records'](seed.read_bytes()))}
    ids = [original[v] for _,v in data['records'](placed.read_bytes())]
    with receipt.open('x') as stream:
        json.dump(dict(before=before,after=after,seed=digest(seed),selected=digest(placed),
                       order=ids),stream,sort_keys=True)
        stream.write('\n')


def rebuild(seed, plan):
    check(sha256(seed).hexdigest()==plan['seed'],'wrong string seed')
    rows = data['records'](seed)
    ids = plan['order']
    check(all(type(i) is int for i in ids) and sorted(ids)==list(range(len(rows)))
          and ids[-1]==len(rows)-1,'invalid string permutation')
    blob = b''.join(rows[i][1] for i in ids)
    check(blob!=seed and sha256(blob).hexdigest()==plan['selected'],'wrong string layout')
    return blob


def replay(work, sdk, receipt):
    plan = json.loads(receipt.read_text())
    linked = work/'linked'
    out = work/'pooled'
    modes = ('control','trial')
    check(plan['before']=={m:digest(linked/m/'soffice.bin') for m in modes},'stale desktop')
    blob = rebuild((work/'desktop/profile/pool.bin').read_bytes(),plan)
    out.mkdir()
    (out/'pool.bin').write_bytes(blob)
    subprocess.run(['bash',here/'desktop-pool251.sh',work,sdk,out],check=True)
    check(plan['after']=={m:digest(out/m/'soffice.bin') for m in modes},'wrong pooled links')
    layout = runpy.run_path(str(here/'class-map251.py'))['rows']
    for mode in modes:
        checksum,rows = layout(out/mode)
        check(rows==layout(linked/mode)[1], 'code ownership moved')
        if mode=='trial':
            with (out/mode/'class.link').open('x') as stream:
                print(checksum,'-',file=stream)
                for pos,n,obj,_ in rows:
                    print(f'0x{pos:08x} 0x{n:x} {obj}',file=stream)
    return out


if __name__=='__main__':
    {'prepare':prepare,'verify':verify,'seal':seal,'replay':replay}[sys.argv[1]](*map(Path,sys.argv[2:]))
