"""Generate a relocation-free command catalog from the installed en-US defaults."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
root=Path(sys.argv[1])
oor='{http://openoffice.org/2001/registry}'
name=oor+'name'
lang='{http://www.w3.org/XML/1998/namespace}lang'
fields=['Label','ContextLabel','PopupLabel','TooltipLabel','TargetURL','IsExperimental','Properties']
def order(n):
    data=n.attrib[name].encode('utf-16-be')
    return len(data),data
for module in ('GenericCommands','WriterCommands','CalcCommands','DrawImpressCommands'):
    data=ET.parse(root/(module+'.lazy')).getroot()
    assert data.attrib[name]==module and len(data)==1 and data[0].attrib[name]=='UserInterface'
    assert [x.attrib[name] for x in data[0]]==['Commands','Popups']
    print('if (m_aConfigCmdAccess.endsWith(u".'+module+'/UserInterface/Commands")) {')
    print('static constexpr char rows[] =')
    offsets={}
    cursor=0
    for section in data[0]:
        seen=set()
        for n in sorted(section,key=order):
            key=n.attrib[name]
            assert key and key not in seen and n.attrib[oor+'op']=='replace',key
            seen.add(key)
            values={}
            for p in n:
                k=p.attrib[name]
                assert k in fields and k not in values and len(p)==1 and p[0].tag=='value' and not len(p[0]),(key,k)
                assert p[0].get(lang,'en-US')=='en-US'
                values[k]=p[0].text or ''
            assert values.get('IsExperimental','false') in ('false','true')
            assert 0<=int(values.get('Properties','0'))<256
            row=[key,*(values.get(k,'') for k in fields[:5]),str(int(section.attrib[name]=='Popups')),str(int(values.get('IsExperimental')=='true')),values.get('Properties','0')]
            raw=('\0'.join(row)+'\0').encode()
            assert key.isascii()
            offsets.setdefault(key,cursor)
            cursor+=len(raw)
            print('"'+''.join(chr(b) if 32<=b<127 and b not in (34,63,92) else '\\%03o'%b for b in raw)+'"')
    if '--direct' in sys.argv:
        print('; static constexpr unsigned index[]={'+','.join(str(offsets[k]) for k in sorted(offsets))+'};')
        print('index251=index; count251=sizeof(index)/sizeof(index[0]); return rows; }')
    else: print('; return rows; }')
