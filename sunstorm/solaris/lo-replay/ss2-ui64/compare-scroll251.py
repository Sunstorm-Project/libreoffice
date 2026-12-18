"""Compare same document, X11 mode and CDE geometry with previous scroll build."""
from PIL import Image, ImageChops
from pathlib import Path
import sys
for app in sys.argv[1:]:
    for tag in ('scroll-'+app+'-base','first-scroll-'+app+'-x','scroll-'+app+'-x'):
        rows=[list(map(int,r.split())) for r in Path(tag+'.txt').read_text().splitlines()[1:]]
        assert rows[-1][0]-rows[0][0]>=70
        settled=max(r for r in rows if r[0]<=rows[0][0]+48)
        end=rows[-1]
        log=Path(tag+'.log').read_text().splitlines()
        reads=[int(x.split()[4]) for x in log if ' XGetImage' in x]
        print(tag, 'brk before/peak KiB',settled[3],max(x[3] for x in rows),'peak RSS',max(x[1] for x in rows),'large reads',len(reads),sum(reads),'major delta',end[-1]-settled[-1])
    for phase in ('start','down','back'):
        path='scroll-'+app+'-x-'+phase+'.png'
        a,b=[Image.open(p+path).convert('RGB') for p in ('first-','')]
        assert a.size==b.size==(1152,900)
        diff=ImageChops.difference(a,b)
        print(app,phase,diff.getbbox(),sum(c for c,col in diff.getcolors(1152*900) if col!=(0,0,0)))
