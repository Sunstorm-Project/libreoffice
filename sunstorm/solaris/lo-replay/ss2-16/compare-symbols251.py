"""Compare 16 MiB Calc SS2 trials without mixing guest and host clocks."""
from pathlib import Path
from itertools import groupby
import sys
base=Path(__file__).resolve().parent
def stable(prefix,phase):
    path=base.parent/'ss2-ui32'/f'{prefix}strip-calc-{phase}.txt'
    rows=[list(map(int,r.split())) for r in path.read_text().splitlines()[1:]]
    for _,group in groupby(rows,key=lambda r:r[-1]):
        active=list(group)
        a,b=active[0],active[-1]
        dt=b[0]-a[0]
        if dt>=10 and sum(b[4:6])-sum(a[4:6])<20*dt:
            yield [a[0]-rows[0][0],b[0]-rows[0][0],a[3],a[1],sum(a[4:6]),a[-1]]
def devices(prefix):
    rows=[s.split() for s in (base/(prefix+'calc-io.tsv')).read_text().splitlines()]
    launch=[r for r in rows if r[0]=='launch' and int(r[6])<4000000]
    if not launch: raise ValueError('missing launch point')
    previous=launch[-1]
    for tag,group in groupby(rows[rows.index(previous)+1:],key=lambda r:r[0]):
        last=list(group)[-1]
        if tag=='launch':continue
        delta=[int(b)-int(a) for a,b in zip(previous[2:],last[2:])]
        if min(delta)<0: raise ValueError('device counter reset')
        yield tag,[delta[i]//1024 for i in (0,1,4)]+[delta[i] for i in (2,6)]
        previous=last
for prefix in sys.argv[1:]:
    print(prefix,'stage, HD read/write KiB, CD read KiB, HD/CD reads')
    for label,data in devices(prefix):print(label,*data)
    print(prefix,'idle start/end (guest s), heap/RSS KiB, cumulative CPU ms, major faults')
    for phase in ['test','again']:
        if (base.parent/'ss2-ui32'/f'{prefix}strip-calc-{phase}.txt').exists():
            for data in stable(prefix,phase):print(phase,*data)
