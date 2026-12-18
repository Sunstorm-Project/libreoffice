"""Paired fresh SS2 boots. Estimate sampling sensitivity, without interpolating peaks."""
from pathlib import Path
from statistics import median
from PIL import Image, ImageChops

def report(tag):
    with Image.open('draw-indexed.png') as a, Image.open('draw-'+tag+'.png') as b:
        assert a.size==b.size==(1152,900)
        diff=ImageChops.difference(a.convert('RGB'),b.convert('RGB'))
        print(tag,'changed bounds',diff.getbbox())
    header,*rows=Path(tag+'.txt').read_text().splitlines()
    assert header.split()=='epoch rssKiB virtKiB brkKiB userMs sysMs minor major'.split()
    rows=[list(map(int,r.split())) for r in rows]
    t0=rows[0][0]
    for r in rows: r[0]-=t0
    assert rows[-1][0]>=60
    rows=[r for r in rows if r[0]<=60]
    assert len(rows)>=55 and rows[-1][0]>=59
    peak=max(rows,key=lambda x:x[1])
    print('peak second, RSS, brk',peak[0],peak[1],peak[3])
    phases=[max(r[1] for r in rows if r[0]%5==i) for i in range(5)]
    print('5s phase peaks',phases)
    print('last 10s major faults',rows[-1][-1]-rows[-11][-1])
    return dict(peak=peak[1],medianRSS51to60=median(r[1] for r in rows if r[0]>50),
                brk=rows[-1][3],cpuMs=sum(rows[-1][4:6]),major=rows[-1][-1],
                minor=rows[-1][-2],virtual=rows[-1][2])
if __name__=='__main__':
    a,b=map(report,['eager-1s','lazy-1s'])
    print('eager',a)
    print('lazy',b)
    print('lazy minus eager',{k:b[k]-v for k,v in a.items()})
