"""Limit File > New launchers in the staged Solaris build. Preserve filters."""
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

registry=Path(sys.argv[1])
name='{http://openoffice.org/2001/registry}name'
def entries(root):
    for menus in root.iter('node'):
        if menus.get(name)!='Menus': continue
        for group in menus.findall('node'):
            if group.get(name)!='New': continue
            for item in group.findall('node'):
                for prop in item.findall('prop'):
                    if prop.get(name)=='URL':
                        yield group,item,prop.findtext('value','').partition('?')[0]

for module,factory in [('writer','swriter'),('draw','sdraw'),('calc','scalc')]:
    assert any(url=='private:factory/'+factory for _,_,url in entries(ET.parse(registry/(module+'.xcd'))))
for module,factory in [('impress','simpress'),('math','smath'),('base','sdatabase')]:
    path=registry/(module+'.xcd')
    raw=path.read_bytes()
    tree=ET.fromstring(raw)
    (parent,item),=[(g,i) for g,i,url in entries(tree) if url=='private:factory/'+factory]
    # Keep namespace declarations and QName-valued attributes byte-for-byte.
    marker=('<node oor:name="'+item.attrib[name]+'" oor:op="replace">').encode()
    assert not item.findall('node')
    pos=raw.index(marker)
    new=raw[:pos]+raw[raw.index(b'</node>',pos)+7:]
    parent.remove(item)
    assert ET.tostring(ET.fromstring(new))==ET.tostring(tree)
    path.write_bytes(new)
    print('Removed New launcher',module)
