"""Compare the generated SPARC records with the staged upstream XML."""
import json,re,sys
from pathlib import Path
from xml.etree import ElementTree as ET
base=Path(sys.argv[1])/'share/config/soffice.cfg/modules'
groups=json.load(open('toolbar251.json'))
header=Path('toolbar251.hxx').read_text()
icons=Path('icons251.h').read_text().split('bits251[][128]={')[1]
pixels=[r for r in icons.splitlines() if r.startswith('{')]
for row in pixels:
    values=list(map(int,row[1:-2].split(',')))
    assert len(values)==128 and max(values)<=255 and min(values)>=0 and any(values)
for module,bars in groups.items():
    packed=header.split(module+'Tools[]={')[1].split('{nullptr')[0]
    rows=re.findall(r'^\{"([^"]+)","[^"]+",([012]),(-?\d+)\},$',packed,re.M)
    expected=[]
    for name,sections in bars.items():
        xml=ET.parse(base/module/'toolbar'/(name+'.xml'))
        source=[e.attrib['{http://www.w3.org/1999/xlink}href'] for e in xml.getroot()
                if e.tag.endswith('}toolbaritem') and e.get('{http://openoffice.org/2001/toolbar}visible')!='false']
        assert source==sum(sections,[])
        for j,section in enumerate(sections):
            expected.extend((cmd,str(0 if k else 1 if j else 2)) for k,cmd in enumerate(section))
    assert [(cmd,b) for cmd,b,_ in rows]==expected
    assert all(0<=int(icon)<len(pixels) for _,_,icon in rows)
    print(module,len(rows),'entries verified')
