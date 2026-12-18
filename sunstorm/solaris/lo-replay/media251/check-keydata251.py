"""Compare the split registry with the untouched stage, including later updates."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
ns='{http://openoffice.org/2001/registry}'
name=ns+'name'
def content(n):
    return n.tag,sorted(n.attrib.items()),n.text,tuple(map(content,n))
def read(root,split):
    reg=Path(root)/'libreoffice/share/registry'
    expected=set()
    plain=[]
    modules={}
    for n in ET.parse(reg/'main.xcd').getroot():
        if n.tag!=ns+'component-data' or n.get(name)!='Accelerators':
            plain.append(content(n))
            continue
        for branch in n:
            for group in branch:
                if group.get(name)!='Modules':
                    plain.append((branch.get(name),content(group)))
                    continue
                for m in group:
                    key=(branch.get(name),m.get(name))
                    if key not in modules:
                        assert m.get(ns+'op')=='replace'
                        modules[key]=[]
                    else:
                        assert not split and m.get(ns+'op') is None
                    if split:
                        assert not len(m)
                        p=reg/('.'.join(key)+'.xcu251')
                        expected.add(p)
                        top=ET.parse(p).getroot()
                        assert top.attrib==n.attrib and top.tag==n.tag
                        assert len(top)==len(top[0])==len(top[0][0])==1
                        assert top[0].attrib==branch.attrib and top[0][0].attrib==group.attrib
                        m=top[0][0][0]
                        assert m.attrib=={name:key[1]}
                    modules[key].extend(map(content,m))
    assert set(reg.glob('*.xcu251'))==expected
    assert (reg/'accelerators.keys251').exists()==split
    return plain,modules
original=read(sys.argv[1],False)
assert original==read(sys.argv[2],True)
print('Verified all unrelated components, globals,',len(original[1]),'sets and',sum(map(len,original[1].values())),'ordered key entries')
