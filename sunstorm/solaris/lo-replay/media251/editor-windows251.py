# SPDX-License-Identifier: MPL-2.0
"""Group SPARC editor text by observed operation, preserving data and ABI."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
window = runpy.run_path(str(here/'window-order251.py'))
trace = window['windows']['executed']
place = runpy.run_path(str(here/'window-place251.py'))
check = window['check']
editors = {'libsclo.so':('calc',1,9,10), 'libswlo.so':('writer',11,20,22),
           'libsdlo.so':('draw',23,30,31)}


def observed(binary, guest):
    app,start,reopen,end = editors[binary.name]
    labels = runpy.run_path(str(here.parent/'ss2-16/heap-report251.py'))['phases']()[1]
    check((guest/'tags52').read_text().splitlines() ==
          [f'{i} {tag}' for i,tag in enumerate(labels,1)], 'unexpected operations')
    source = guest/'blocks52'
    addr,offset,text = trace['code'](binary)
    bases = trace['infer'](source,addr,text)
    check(all(not base%4096 and 0 <= base < 2**32-addr-len(text) for base in bases),
          'bad editor address')
    entries = {}
    groups = {n:[] for n in range(1,32)}
    for pos,length,count,mask in trace['matches'](source,addr,text,bases):
        # Short and ambiguous sequences are weak evidence in a system trace.
        if length < 16 or not any(mask & (1<<n) for n in range(start,end+1)):
            continue
        check(pos%4 == length%4 == 0 and count>0, 'invalid editor block')
        key = len(entries)
        entries[key] = (offset+pos,length)
        for n in range(start,end+1):
            if mask & (1<<n):
                groups[n].append(key)
    check(groups[start] and groups[reopen], 'missing editor launch')
    print(app,'entries',len(entries),'first',len(groups[start]),'reopen',len(groups[reopen]))
    return entries,list(groups.items())


def arrange(binary, link, original, guest, output):
    rows,keys,adjust = window['read_layout'](binary,link)
    blocks,activity,phases = window['masks'](rows,adjust,*observed(binary,guest))
    app = editors[binary.name][0]
    def cost(order):
        check(sorted(order)==list(range(len(rows))), 'bad editor permutation')
        counters = window['pages'](rows,order,blocks,phases)
        return [counters[app,width][1:] for width in (4,8)]
    baseline = cost(range(len(rows)))
    print('control',baseline)
    def score(c):
        return sum(width*row[1] for width,row in zip((4,8),c))
    best = score(baseline)
    # For module addresses we have a phase mask, not ordered interval hits.
    # Keep the link source order within a phase group as a candidate too.
    for tag,order in window['candidates'](rows,activity,phases):
        current = cost(order)
        if any(a>b for trial,old in zip(current,baseline) for a,b in zip(trial,old)):
            continue
        value = score(current)
        if value < best:
            best,selected = value,order
            print(tag,current,flush=True)
    check(best<score(baseline), 'no improving editor order')
    _,tail = place['plan'](original)
    with output.open('x') as stream:
        print('.text : {',file=stream)
        for i in selected:
            print('  '+keys[i],file=stream)
        stream.write('}'+tail)


def verify(binary, link, original, candidate, newmap, script):
    def load(path, layout):
        rows,names,_ = window['read_layout'](path,layout)
        return (place['ops']['Elf'](path.read_bytes()),
                {key:(pos,n) for key,(pos,n,_,_) in zip(names,rows,strict=True)})
    old,a = load(binary,link)
    new,b = load(candidate,newmap)
    order,tail = place['plan'](script)
    check(tail==place['plan'](original)[1] and order==list(b), 'wrong editor placement')
    place['verify_text'](old,new,a,b,lambda key:key)


if __name__ == '__main__':
    command,*args = sys.argv[1:]
    {'arrange':arrange,'verify':verify}[command](*map(Path,args))
