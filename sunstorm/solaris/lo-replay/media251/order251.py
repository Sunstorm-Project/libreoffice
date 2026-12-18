"""Group frequently re-read .text inputs without changing constructor order."""
from pathlib import Path
import re,hashlib,collections,math
root=Path('/tmp/desktop251-local/profiled')
pages=collections.Counter()
with open('/out/media251/office-pages.txt') as stream:
    assert stream.readline().split()[1]==hashlib.sha256((root/'check.so').read_bytes()).hexdigest()
    for line in stream:
        a,b=map(int,line.split())
        pages.update(range(a//4096,(b+4095)//4096))
rows=[]
for line in (root/'text.map').open():
    m=re.match(r'^ \.text +0x([a-f0-9]+) +0x([a-f0-9]+) +(/(?:tmp/check/workdir/|out/media251/)[^ ()]+\.o)$',line.rstrip())
    if not m: continue
    a,size=[int(n,16) for n in m.groups()[:2]]
    if not size:continue
    b=a+size
    volume=sum((min(b,4096*(i+1))-max(a,i*4096))*pages[i] for i in range(a//4096,(b+4095)//4096))
    band=int(math.log2(1+volume/size))
    rows.append((band,a,size,volume,m[3]))
assert len(rows)>1000 and len(set(r[-1] for r in rows))==len(rows)
rows.sort(key=lambda r:(-r[0],r[1]))
with (root/'order.ld').open('w') as out:
    print('.text : {',file=out)
    for band,a,size,vol,name in rows:print('  '+name+'(.text)',file=out)
    print('}',file=out)
for band in sorted(set(r[0] for r in rows),reverse=True):
    part=[r for r in rows if r[0]==band]
    print(band,len(part),sum(r[2] for r in part)//1024,sum(r[3] for r in part)//1024)
