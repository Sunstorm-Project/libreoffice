"""Compare guest telemetry at the last sample before scrolling and after return."""
from pathlib import Path
from PIL import Image, ImageChops
import sys,os
base=os.environ.get("BASE_PREFIX","")

def measure(tag):
    log=Path(tag+'.log').read_text().splitlines()
    times=[int(l.split()[1]) for l in log if l.startswith('scroll ')]
    assert times and max(times)-min(times)>=7
    rows=[list(map(int,l.split())) for l in Path(tag+'.txt').read_text().splitlines()[1:]]
    before=max(r for r in rows if r[0]<min(times))
    after=min(r for r in rows if r[0]>=max(times)+5)
    print(tag, 'pre-scroll RSS/heap KiB',before[1],before[3],
          'CPU ms',sum(before[4:6]),'major',before[-1],
          'scroll heap peak',max(r[3] for r in rows if before[0]<=r[0]<=after[0]),
          'scroll CPU ms',sum(after[4:6])-sum(before[4:6]),'scroll major',after[-1]-before[-1])

for app in sys.argv[2:]:
    tag='scroll-'+app+'-x'
    measure(base+tag)
    measure(sys.argv[1]+tag)
    for phase in ('start','down','back'):
        a,b=[Image.open(p+tag+'-'+phase+'.png').convert('RGB') for p in (base,sys.argv[1])]
        assert a.size==b.size==(1152,900)
        d=ImageChops.difference(a,b)
        print(phase,d.getbbox())
