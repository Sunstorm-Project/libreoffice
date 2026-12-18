"""Move complete optional default trees out of XCD while retaining their schemas."""
import re,sys,xml.etree.ElementTree as ET
from pathlib import Path
root=Path(sys.argv[1])
ns='{http://openoffice.org/2001/registry}'
targets={'org.openoffice.Office.TableWizard':'main.xcd',
         'org.openoffice.Office.PresenterScreen':'impress.xcd',
         'org.openoffice.Office.UI.Effects':'impress.xcd'}
if __import__('os').getenv('LEAN_CONFIG251')=='1':
    import runpy
    targets.update(dict.fromkeys(runpy.run_path('extra-trees251.py')['trees'],'main.xcd'))
def key(e):
    return e.get(ns+'package','')+'.'+e.get(ns+'name','')
found={}
updates={}
for p in sorted(root.rglob('*.xcd')):
    raw=p.read_bytes()
    tree=ET.fromstring(raw)
    source=[n for n in tree if n.tag==ns+'component-data' and key(n) in targets]
    if not source:continue
    header=re.search(rb'<oor:data\b[^>]*>',raw)[0].split(b' ',1)[1][:-1]
    def extract(m):
        doc=m[0].replace(b'<oor:component-data',b'<oor:component-data '+header,1)
        node=ET.fromstring(doc)
        k=key(node)
        if k not in targets:return m[0]
        if len(node):
            assert p==root/targets[k] and k not in found,(p,k)
            found[k]=doc
        else:
            assert len(node.attrib)==2 and not (node.text or '').strip()
        return b''
    out=re.sub(rb'<oor:component-data\b[^>]*?(?:/>|>.*?</oor:component-data>)',extract,raw,flags=re.S)
    assert [ET.tostring(e) for e in tree if e not in source]==[ET.tostring(e) for e in ET.fromstring(out)]
    for n in source:
        if len(n):assert ET.tostring(n).strip()==ET.tostring(ET.fromstring(found[key(n)])).strip()
    updates[p]=out
assert found.keys()==targets.keys(),found.keys()
for k,doc in found.items():
    (root/(k+'.optional')).write_bytes(doc)
    print(k,len(doc),len(ET.fromstring(doc).findall('.//node')))
for p,out in updates.items():p.write_bytes(out)
