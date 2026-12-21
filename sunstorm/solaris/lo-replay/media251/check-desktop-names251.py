"""Check desktop name relocation against an independent byte and page walk."""
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import runpy
import sys

ops = runpy.run_path(str(Path(__file__).with_name('desktop-names251.py')))
check = ops['check']


def reject(fn,message):
    try:
        fn()
    except ValueError as err:
        check(str(err)==message,err)
        return
    raise ValueError('accepted bad input '+message)


def tally(groups,before,after):
    # Relocate every byte of a sampled word. A single word can overlap
    # two different strings and map to discontiguous destination pages.
    offsets = {}
    for src,dest in zip(before.sy,after.sy,strict=True):
        start = src[0]
        if start!=dest[0]:
            root = before.t.rfind(b'\0',0,start)+1
            stop = before.t.index(0,start)+1
            for x in range(root,stop):
                y = x+dest[0]-start
                check(offsets.setdefault(x,y)==y and before.t[x]==after.t[y],
                      'inconsistent suffix')
    pages = defaultdict(set)
    base = before.ss[3]
    for j,(phase,words) in enumerate(groups):
        for word in words:
            if base<=word<base+len(before.t):
                for off in range(word-base,min(word-base+4,len(before.t))):
                    for size in (4,8):
                        pages[size,phase,j].add((base+offsets.get(off,off))//(1024*size))
    counts = {}
    for name,start,second,end in [('calc',1,9,10),('writer',11,20,22),('draw',23,30,31)]:
        for size in (4,8):
            by_phase = defaultdict(set)
            total = 0
            for (k,n,j),row in pages.items():
                if k==size and start<=n<=end:
                    by_phase[n].update(row)
                    total += len(row)
            counts[name,size] = (total,len(set().union(*by_phase.values())),
                                 sum(map(len,by_phase.values())),len(by_phase[start]),
                                 len(by_phase[second]))
    return counts


def test(program,source,guest,path):
    trace,groups = ops['profile']['read'](source,guest)
    exe = ops['probes']['stage']['Executable']((program/'soffice.bin').read_bytes())
    ops['match'](trace,exe)
    runs = ops['probes']['streams'](program,exe)
    limit = ops['prefix'](exe,runs)
    after = ops['place'](exe,runs,path)
    _,first,phases,ranges = ops['words'](exe,groups)
    for image in (exe,after):
        check(ops['visits'](image,first,phases,ranges)==tally(groups,exe,image),
              'page walk mismatch')
    reject(lambda:ops['match'](trace,after),'unmatched desktop profile')
    reject(lambda:ops['place'](after,runs,path),'wrong desktop name control')
    lines = path.read_text().splitlines()
    order = [int(i) for i in lines[2:]]
    reject(lambda:ops['apply'](exe,order[:-1],limit),'invalid name order')
    reject(lambda:ops['apply'](exe,order[:-1]+[order[-2]],limit),'invalid name order')
    order[limit],order[limit-1] = order[limit-1],order[limit]
    reject(lambda:ops['apply'](exe,order,limit),'invalid name order')
    with TemporaryDirectory() as tmp:
        bad = Path(tmp)/'wrong.order'
        lines[1]='0'*64
        bad.write_text('\n'.join(lines)+'\n')
        reject(lambda:ops['place'](exe,runs,bad),'wrong desktop name result')
    reject(lambda:ops['validate']({'a':[1,2]},{'a':[0,3]}),'lookup cost increased')
    print('Checked both page walks and seven negative cases')


if __name__ == '__main__':
    test(*map(Path,sys.argv[1:]))
