"""Two private 64 MiB boots, same binary. Sample the first settled minute."""
from pathlib import Path
from PIL import Image,ImageChops

def sample(name):
    lines=Path(name+'.txt').read_text().splitlines()
    assert lines[0]=='epoch rssKiB virtKiB brkKiB userMs sysMs minor major'
    rows=[list(map(int,x.split())) for x in lines[1:]]
    rows=[x for x in rows if x[0]-rows[0][0]<=60]
    elapsed=rows[-1][0]-rows[0][0]
    assert 55<=elapsed<=60 and rows[-1][-1]-rows[-2][-1]<20
    _,rss,virt,brk,user,sys,minor,major=rows[-1]
    return dict(seconds=elapsed,peakRSS=max(x[1] for x in rows),rssKiB=rss,
                virtKiB=virt,brkKiB=brk,cpuMs=user+sys,minor=minor,major=major)

def same(a,b):
    with Image.open(a+'.png') as x,Image.open(b+'.png') as y:
        assert x.size==y.size==(1152,900)
        assert not ImageChops.difference(x.convert('RGB'),y.convert('RGB')).getbbox()

same('draw-standard','draw-indexed')
same('draw-on-demand','draw-indexed-panel')
a,b=map(sample,['standard','indexed'])
print('standard',a)
print('indexed',b)
print('difference', {k:b[k]-v for k,v in a.items()})
