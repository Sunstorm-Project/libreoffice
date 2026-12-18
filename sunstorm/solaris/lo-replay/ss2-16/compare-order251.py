"""Validate matched Calc outputs and compare .text reads separately from disk totals."""
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from PIL import Image,ImageChops
import runpy,sys
io=runpy.run_path('keys16-report.py')['io']
tags=sys.argv[1:] or ['fault16','order16']
stages=['blank','first','formula','repeat','recalc','home','shortcut','cancel','again','scroll','back','saved','test-exit']
ui=Path('../ss2-ui64')
office='{urn:oasis:names:tc:opendocument:xmlns:office:1.0}'
table='{urn:oasis:names:tc:opendocument:xmlns:table:1.0}'
def load(tag):
    stats=io(Path(tag+'-io.tsv'))
    assert list(stats)[:len(stages)+1]==['test-base']+stages
    assert list(stats)[len(stages)+1:] in ([],['again-base','reopen','again-exit'])
    bounds=Path(tag+'-text.tsv')
    if bounds.exists():
        start,stop=map(int,bounds.read_text().split())
    else:
        assert tag in ('fault16','order16')
        start,stop=0x66fe9c,0x337fb20
    prev=stats['test-base'][0]
    delta={}
    for phase in stages:
        delta[phase]=stats[phase][0]-prev
        prev=stats[phase][0]
    with ZipFile('../ss2-ui32/'+tag+'-strip-calc.ods') as f:
        assert not f.testzip()
        root=ET.fromstring(f.read('content.xml'))
        cells=[(n.get(office+'value'),n.get(table+'formula')) for n in root.iter(table+'table-cell')][:4]
        assert cells==[('21',None),('42','of:=[.A1]*2'),('21',None),('42','of:=[.A3]*2')],cells
    rows=Counter()
    pages=Counter()
    for line in Path(tag+'-pages.tsv').read_text().splitlines():
        phase,name,page,n=line.split()
        if name=='libsofficeapp.so' and int(page)*4096<stop and (int(page)+1)*4096>start:
            pages[phase]+=1
            rows[phase]+=int(n)
    return delta,rows,pages
a,b=map(load,tags)
for stage in ('recalc','shortcut','again','scroll','back','saved'):
    images=[Image.open(ui/(t+'-'+stage+'.png')).convert('RGB') for t in tags]
    print(stage,'pixel diff bounding box',ImageChops.difference(*images).getbbox())
print('phase total MiB A B / core code page reads MiB A B / distinct code pages A B')
for stage in stages:
    print(stage,*[round(s[0][stage]/1048576,3) for s in (a,b)],*([round(s[1][stage]/1048576,3) for s in (a,b)]+[s[2][stage] for s in (a,b)] if stage in a[1] else []))
for phases in [stages[1:5],stages[3:5],stages[:-1],stages]:
    print(phases[0],phases[-1],*[round(sum(s[0][k] for k in phases)/1048576,3) for s in (a,b)])
