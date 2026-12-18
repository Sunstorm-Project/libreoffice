"""Change the three packaged sidebar defaults without overwriting user profiles."""
from pathlib import Path
from xml.etree import ElementTree as ET
import sys
p=Path(sys.argv[1])
raw=p.read_bytes()
root=ET.fromstring(raw)
oor='{http://openoffice.org/2001/registry}'
views,=[n for n in root.iter(oor+'component-data') if n.get(oor+'name')=='Views' and n.get(oor+'package')=='org.openoffice.Office' and n.find("node[@"+oor+"name='Windows']") is not None]
windows=views.find("node[@"+oor+"name='Windows']")
for app in ('scalc','sdraw','swriter'):
    key=app+'/10336'
    entry,=[n for n in windows.findall('node') if n.get(oor+'name')==key]
    value,=[n.find('value') for n in entry.findall('prop') if n.get(oor+'name')=='Visible']
    if value.text!='true': raise ValueError('review changed sidebar default for '+key)
    value.text='false'
    start=raw.index(b'<node oor:name="'+key.encode()+b'"')
    stop=raw.index(b'</node>',start)
    raw=raw[:start]+raw[start:stop].replace(b'<value>true</value>',b'<value>false</value>',1)+raw[stop:]
if ET.tostring(root)!=ET.tostring(ET.fromstring(raw)): raise ValueError('unexpected registry changes')
p.write_bytes(raw)
print('Verified on-demand sidebar defaults in Calc, Draw and Writer')
