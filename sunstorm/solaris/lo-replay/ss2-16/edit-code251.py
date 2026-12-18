"""Partition core .text page traffic by linker input bytes, not call counts."""
import gzip
from collections import Counter,defaultdict
from pathlib import Path
import sys,hashlib
start=0x66fe9c
stop=0x337fb20
binary=Path(sys.argv[1])/'libreoffice/program/libsofficeapp.so'
assert hashlib.sha256(binary.read_bytes()[start:stop]).hexdigest()=='18a809d7ba644d6d8857acef0dbb59bcbad4e3048e6582087f6268e7d07dfc5a'
pages=defaultdict(Counter)
for line in Path('fault16-pages.tsv').read_text().splitlines():
    phase,name,page,n=line.split()
    if name=='libsofficeapp.so':pages[phase][int(page)]+=int(n)
mapping=defaultdict(Counter)
cursor=start
for line in gzip.open('fault16-text.gz','rt'):
    addr,size,name=line.split()
    a,n=int(addr,16),int(size,16)
    if not n: continue
    assert a==cursor
    cursor=a+n
    name=name.removeprefix('/tmp/check/workdir/CxxObject/').replace('/out/media251/','overlay/')
    for p in range(a//4096,(a+n+4095)//4096):
        mapping[p][name]+=min(cursor,(p+1)*4096)-max(a,p*4096)
assert cursor==stop
for phase,traffic in pages.items():
    units=Counter()
    mods=Counter()
    for p,n in traffic.items():
        assert n%4096==0
        for unit,b in mapping[p].items():
            units[unit]+=b*n//4096
            mods[unit.split('/')[0]]+=b*n//4096
    print(phase,'core text KiB',round(units.total()/1024))
    print('modules KiB',[(m,round(b/1024)) for m,b in mods.most_common(12)])
    print('objects KiB',[(u,round(b/1024)) for u,b in units.most_common(8)])
    distinct={p for p in traffic if mapping[p]}
    print('distinct pages',len(distinct),'reads',sum(traffic[p]//4096 for p in distinct))
    if phase in ('repeat','recalc'):
        prev=pages['first' if phase=='repeat' else 'formula']
        print('also read in first equivalent entry',sum(p in prev for p in distinct))
