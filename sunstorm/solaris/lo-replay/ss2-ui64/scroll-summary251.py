"""Measure the same Page Down and Ctrl+Home interval from the first server copy."""
from pathlib import Path
from PIL import Image,ImageChops
import sys
for app in sys.argv[1:]:
    new='scroll-'+app+'-x'
    for tag in ['signed-'+new,new]:
        log=Path(tag+'.log').read_text().splitlines()
        events=[int(l.split()[1]) for l in log if l.startswith('scroll ')]
        assert events and max(events)-min(events)>=7
        rows=[list(map(int,l.split())) for l in Path(tag+'.txt').read_text().splitlines()[1:]]
        before=max(r for r in rows if r[0]<min(events))
        after=min(r for r in rows if r[0]>=max(events)+5)
        peak=max(r[3] for r in rows if before[0]<=r[0]<=after[0])
        print(tag,'elapsed',after[0]-before[0],'heap KiB',before[3],peak,'CPU ms',sum(after[4:6])-sum(before[4:6]),'major',after[-1]-before[-1])
    for phase in ['down','back']:
        a,b=[Image.open(p+new+'-'+phase+'.png').convert('RGB') for p in ('first-','')]
        assert a.size==b.size==(1152,900)
        diff=ImageChops.difference(a,b)
        print(app,phase,diff.getbbox())
        assert not diff.getbbox()
