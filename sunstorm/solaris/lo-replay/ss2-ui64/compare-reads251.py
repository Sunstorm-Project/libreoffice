"""Compare diagnostic runs. Allocation totals describe traffic, not live memory."""
import runpy,sys
from pathlib import Path
report=runpy.run_path('compare-ui251.py')['report']
def measure(tag):
    data=report(tag)
    lines=Path(tag+'.log').read_text().splitlines()
    assert any('Motif panel' in l for l in lines)
    events=[l.split() for l in lines if l.startswith('large ')]
    assert events
    reads=[int(e[4]) for e in events if e[5].startswith('libX11.') and e[6]=='XGetImage']
    images=[int(e[4]) for e in events if e[2]=='c' and e[5].startswith('libpixman-')]
    data.update(reads=len(reads),readBytes=sum(reads),largestImage=max(images,default=0),imageBytes=sum(images))
    return data
a,b=map(measure,sys.argv[1:])
print(a,b,sep='\n')
print('difference',{k:b[k]-v for k,v in a.items()})
