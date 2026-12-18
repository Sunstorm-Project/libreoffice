"""Input-object disk bytes, including read-ahead. Require identity-matched map."""
from pathlib import Path
import bisect,sys,runpy,contextlib,os
from collections import Counter
layout=Path(sys.argv.pop())
with open(os.devnull,'w') as sink,contextlib.redirect_stdout(sink):
    d=runpy.run_path('faults251.py')
rows=[]
for line in layout.read_text().splitlines():
    a,b,p=line.split('\t')
    rows.append((int(a),int(b),p))
starts=[r[0] for r in rows]
base,stop=next((a,b) for a,b,k in d['sections'](d['stage']/'libreoffice/program/libsofficeapp.so') if k=='.text')
# SPARC build uses the same virtual and file address for .text.
assert base==starts[0] and stop==rows[-1][1]
assert sum(b-a for a,b,p in rows)==stop-base
assert all(x[1]==y[0] for x,y in zip(rows,rows[1:]))
prior=0
for tag,(total,ops) in d['check'].items():
    c=Counter()
    want=0
    for off,length in d['reads'][prior:ops]:
        for name,kind,pos,n in d['classify'](off,length):
            if name!='libsofficeapp.so' or kind!='.text':continue
            want+=n
            i=bisect.bisect_right(starts,pos)-1
            while n:
                a,b,p=rows[i]
                step=min(n,b-pos)
                assert a<=pos<b
                c[p]+=step
                pos+=step
                n-=step
                i+=1
    assert sum(c.values())==want
    for p,n in c.most_common():
        module=p.partition('/')[0]
        if p.startswith('workdir/UnpackedTarball/'):
            module=p.split('/')[2]
        print(tag,module,p,n,sep='\t')
    prior=ops
