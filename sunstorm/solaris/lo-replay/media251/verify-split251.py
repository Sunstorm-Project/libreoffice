"""Compare every registry element with the pre-split installation."""
from pathlib import Path
from collections import Counter
import xml.etree.ElementTree as ET
import sys
before,after=map(Path,sys.argv[1:])
oor='{http://openoffice.org/2001/registry}'
def serialize(e):
    return e.tag,tuple(sorted(e.attrib.items())),e.text,tuple(serialize(c) for c in e)
parts={}
for f in after.glob('*.lazy'):
    e=ET.parse(f).getroot()
    assert e.tag==oor+'component-data' and e.get(oor+'name')==f.stem
    assert e.get(oor+'package')=='org.openoffice.Office.UI'
    parts[f.stem]=serialize(e)
assert parts
seen=Counter()
for source in before.rglob('*.xcd'):
    relative=source.relative_to(before)
    expected=[]
    for e in ET.parse(source).getroot():
        key=e.get(oor+'name')
        if e.tag==oor+'component-data' and key in parts and e.get(oor+'package')=='org.openoffice.Office.UI':
            if relative.parent==Path('res'):
                assert not len(e) and len(e.attrib)==2
            else:
                assert parts[key]==serialize(e)
                seen[key]+=1
        else:
            expected.append(serialize(e))
    assert expected==[serialize(e) for e in ET.parse(after/relative).getroot()],relative
assert seen==Counter(parts.keys())
print('Verified',len(parts),'UI sections and remaining registry order')
