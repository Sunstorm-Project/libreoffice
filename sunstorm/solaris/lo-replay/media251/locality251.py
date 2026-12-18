"""Regroup only text. Preserve all input order for data and constructors."""
from pathlib import Path
import sys,runpy,re
sys.argv=['core-pages251.py','../ss2-ui64/coremap-1s.log']
info=runpy.run_path('core-pages251.py')
rows=[]
seen=set()
with Path('/tmp/desktop251-local/text-read/layout.map').open() as f:
    for line in f:
        if not re.match(r'^ \.text(?:\.|\s)',line):continue
        name,*data=line.split()
        if not data:data=next(f).split()
        if len(data)!=3 or not data[0].startswith('0x'):continue
        addr,size=[int(x,16) for x in data[:2]]
        obj=data[2]
        if not size or not obj.startswith(('/tmp/check/workdir/','/out/media251/')):continue
        if not re.fullmatch(r'[.a-zA-Z0-9_$]+',name) or not obj.endswith('.o'):continue
        if not 0x65a404<=addr<0x339c0b4:continue
        assert (obj,name) not in seen
        seen.add((obj,name))
        active=info['overlap'](addr,size)
        tier=0 if active==size else 1 if active*2>=size else 2 if active else 3
        rows.append((tier,addr,obj,name,size))
assert len(rows)>5000
with Path('locality251.ld').open('w') as out:
    print('.text : {',file=out)
    for _,_,obj,name,_ in sorted(rows):print('  '+obj+'('+name+')',file=out)
    print('}',file=out)
print(len(rows),[sum(row[4] for row in rows if row[0]==i)//1024 for i in range(4)])
