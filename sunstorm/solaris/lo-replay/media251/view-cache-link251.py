"""Replay an existing desktop order with only the private ViewContact input replaced."""
from collections import Counter
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent
stage = runpy.run_path(str(here/'resident-stage251.py'))
cluster = runpy.run_path(str(here/'cluster-writes251.py'))
check = stage['check']
obj = 'svx/source/sdr/contact/viewcontact.o'


def paths(old,new,folder):
    inputs = (old/'body').read_text().splitlines()
    source, = [p for p in inputs if p.endswith('/'+obj)]
    dest = folder/obj
    check((folder/'control.o').read_bytes()==Path(source).read_bytes(), 'unmatched view control')
    check(dest.is_file() and str(dest) not in inputs and
          not any(c.isspace() or c in '()*?[]' for c in str(dest)), 'unsafe drawing input')
    return source,str(dest)


def prepare(old,new,folder):
    source,dest = paths(old,new,folder)
    check((new/'body').read_bytes()==(old/'body').read_bytes(), 'unexpected object inventory')
    script = (old/'order.ld').read_text()
    check(script.count(source+'(')>0 and script.count(source)==script.count(source+'('),
          'missing view selectors')
    (new/'order.ld').write_text(script.replace(str(old)+'/',str(new)+'/').replace(source+'(',dest+'('))
    body = (new/'body').read_text()
    check(body.count(source+'\n')==1, 'ambiguous view object')
    (new/'body').write_text(body.replace(source+'\n',dest+'\n'))


def verify(old,new,folder):
    source,dest = paths(old,new,folder)
    for file in ('entry.o','bind.o','pool.bin','pool.o','libsofficeapp.so'):
        check((old/file).read_bytes()==(new/file).read_bytes(),file)
    for file in ('order.ld','body'):
        restored = (new/file).read_text().replace(dest,source).replace(str(new)+'/',str(old)+'/')
        check(restored==(old/file).read_text(),'unrelated link change')
    a,b = [stage['Executable']((d/'soffice.bin').read_bytes()) for d in (old,new)]
    for name in ('.dynstr','.hash','.gnu.version','.gnu.version_r'):
        check(a.bytes(name)==b.bytes(name),name)
    check(a.names==b.names,'dynamic name order changed')
    for i,(u,v) in enumerate(zip(a.sy,b.sy,strict=True)):
        check(u[0]==v[0] and u[3:]==v[3:], 'symbol attribute drift')
        if u[2]!=v[2]:
            check(b'11ViewContact' in a.names[i] and u[3]&15==2, ('size',a.names[i]))
        if u[5]==0:
            check(u==v,'changed import')
    check(stage['targets'](a).keys()==stage['targets'](b).keys(), 'function exports changed')
    first,second = [cluster['inputs'](root) for root in (old,new)]
    def normalize(row):
        (path,section),delta,rel = row
        return ((path.replace(dest,source).replace(str(new)+'/',str(old)+'/'),section),delta,rel)
    check(Counter(map(normalize,first[1].values()))==Counter(map(normalize,second[1].values())),
          'relocation contract changed')
    ordered = [len({i//4096 for i in writes}) for _,writes in (first,second)]
    check(ordered[1]<=ordered[0], 'more relocation target pages')
    print(len(a.names),'symbol entries,',len(first[1]),'external writes on',ordered,'pages')


if __name__=='__main__':
    {'prepare':prepare,'verify':verify}[sys.argv[1]](*map(Path,sys.argv[2:]))
