"""Place whole input sections using measured 4 KiB edit reads, leaving data order intact."""
from pathlib import Path
from collections import Counter,defaultdict
import hashlib,re
base=Path('/tmp/desktop251-local/dialog251')
data=Path('dialog251.so').read_bytes()
start,end=0x66fe9c,0x337fb20
assert hashlib.sha256(data[start:end]).hexdigest()=='18a809d7ba644d6d8857acef0dbb59bcbad4e3048e6582087f6268e7d07dfc5a'
phases=('repeat','recalc','first','formula')
reads={tag:Counter() for tag in phases}
for line in Path('../ss2-16/fault16-pages.tsv').read_text().splitlines():
    tag,name,page,count=line.split()
    if name!='libsofficeapp.so':continue
    assert int(count)%4096==0
    reads[tag][int(page)]=int(count)//4096
rows=[]
seen=set()
with (base/'layout.map').open() as f:
    for line in f:
        if line.startswith('.fini '):break
        if not re.match(r'^ \.text(?:\.|\s)',line):continue
        section,*rest=line.split()
        if not rest:rest=next(f).split()
        if len(rest)!=3 or not rest[0].startswith('0x'):continue
        a,n=[int(v,16) for v in rest[:2]]
        obj=rest[2]
        if not n or not start<=a<end or not obj.endswith('.o'):continue
        if not re.fullmatch(r'[.a-zA-Z0-9_$]+',section):continue
        assert (obj,section) not in seen
        seen.add((obj,section))
        def density(c):
            return sum((min(a+n,p*4096+4096)-max(a,p*4096))*c[p] for p in range(a//4096,(a+n+4095)//4096))/n
        number,formula,first,second=(density(reads[t]) for t in phases)
        # Keep sections used in both repeat edits together. Stable order within tiers.
        score=min(number,formula)*3+number+formula+(first+second)/4
        tier=next(i for i,t in enumerate((10,6,4,2,1,.5,.1,0)) if score>=t)
        rows.append((tier,a,obj,section,n))
assert len(rows)>15000
with Path('edit-order251.ld').open('w') as f:
    print('.text : {',file=f)
    for _,a,obj,sec,n in sorted(rows):print('  '+obj+'('+sec+')',file=f)
    print('}',file=f)
for i in range(8):
    tier=[r for r in rows if r[0]==i]
    print(i,len(tier),sum(r[-1] for r in tier)//1024,'KiB')
