"""Extract complete per-module UI defaults. Keep namespaces and validate round trips."""
from pathlib import Path
import sys,re,xml.etree.ElementTree as ET
base=Path(sys.argv[1])
oor='{http://openoffice.org/2001/registry}'
package='org.openoffice.Office.UI'
parts={}
changed={}
for path in base.glob('*.xcd'):
    raw=path.read_bytes()
    header=re.search(rb'<oor:data\b[^>]*>',raw)[0].split(b' ',1)[1][:-1]
    def extract(m):
        body=m[0]
        doc=body.replace(b'<oor:component-data',b'<oor:component-data '+header,1)
        e=ET.fromstring(doc)
        name=e.get(oor+'name','')
        if e.get(oor+'package')!=package or not re.fullmatch('[A-Za-z]+(Commands|WindowState)',name) or not len(e):
            return body
        assert name not in parts,name
        parts[name]=doc
        return b''
    out=re.sub(rb'<oor:component-data\b[^>]*?(?:/>|>.*?</oor:component-data>)',extract,raw,flags=re.S)
    ET.fromstring(out)
    if raw!=out: changed[path]=out
assert {'WriterCommands','CalcCommands','DrawWindowState','GenericCommands'}<=parts.keys()
for path in (base/'res').glob('*.xcd'):
    for e in ET.parse(path).getroot():
        if e.get(oor+'package')==package and e.get(oor+'name') in parts:
            assert not len(e) and len(e.attrib)==2
    raw=path.read_bytes()
    def empty(m):
        e=ET.fromstring(b'<oor:data xmlns:oor="http://openoffice.org/2001/registry">'+m[0]+b'</oor:data>')[0]
        return b'' if e.get(oor+'package')==package and e.get(oor+'name') in parts else m[0]
    out=re.sub(rb'<oor:component-data\b[^>]*?/>',empty,raw)
    ET.fromstring(out)
    if raw!=out: changed[path]=out
for name,doc in parts.items():
    (base/(name+'.lazy')).write_bytes(doc)
for path,out in changed.items(): path.write_bytes(out)
print(len(parts),'UI components',sum(map(len,parts.values())),'bytes')
