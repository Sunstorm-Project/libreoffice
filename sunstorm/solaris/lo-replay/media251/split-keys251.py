"""Split installed accelerator modules, preserving global nodes and ordered layers."""
import copy,re,sys
from pathlib import Path
import xml.etree.ElementTree as ET
ns='http://openoffice.org/2001/registry'
ET.register_namespace('oor',ns)
prefix='{'+ns+'}'
name=prefix+'name'
op=prefix+'op'
def split(root):
    main=root/'main.xcd'
    marker=root/'accelerators.keys251'
    assert not marker.exists() and not list(root.glob('*.xcu251'))
    raw=main.read_bytes()
    hdr=re.search(rb'<oor:data\b[^>]*>',raw)[0].split(b' ',1)[1][:-1]
    original={}
    files={}
    def visit(match):
        data=ET.fromstring(match[0].replace(b'<oor:component-data',b'<oor:component-data '+hdr,1))
        if data.get(name)!='Accelerators' or data.get(prefix+'package')!='org.openoffice.Office':
            return match[0]
        for branch in data:
            key=branch.get(name)
            assert key in ('PrimaryKeys','SecondaryKeys')
            for group in branch:
                if group.get(name)=='Global': continue
                assert group.attrib=={name:'Modules'}
                for mod in list(group):
                    module=mod.get(name)
                    assert re.fullmatch(r'com[.]sun[.]star[.][a-zA-Z0-9.]+',module)
                    path=root/(key+'.'+module+'.xcu251')
                    if path not in files:
                        assert mod.attrib=={name:module,op:'replace'}
                        bundle=ET.Element(data.tag,data.attrib)
                        dest=ET.SubElement(ET.SubElement(ET.SubElement(bundle,'node',{name:key}),'node',{name:'Modules'}),'node',{name:module})
                        files[path]=(bundle,dest)
                        original[path]=[]
                    else:
                        assert mod.attrib=={name:module}
                        group.remove(mod)
                    dest=files[path][1]
                    for child in list(mod):
                        original[path].append(ET.tostring(child).strip())
                        dest.append(copy.deepcopy(child))
                        mod.remove(child)
        return ET.tostring(data)
    out=re.sub(rb'<oor:component-data\b[^>]*?(?:/>|>.*?</oor:component-data>)',visit,raw,flags=re.S)
    assert files and len(ET.fromstring(raw))==len(ET.fromstring(out))
    for path,(bundle,dest) in files.items():
        xml=ET.tostring(bundle,encoding='utf-8').replace(b'<oor:component-data ',b'<oor:component-data xmlns:xs="http://www.w3.org/2001/XMLSchema" ',1)
        assert original[path]==[ET.tostring(n).strip() for n in ET.fromstring(xml)[0][0][0]]
        path.write_bytes(xml)
    for path in root.rglob('*.xcd'):
        if path==main: continue
        for data in ET.parse(path).getroot():
            if data.tag==prefix+'component-data' and data.get(name)=='Accelerators':
                assert not len(data),path
    marker.write_text('module shortcut sets v1\n')
    main.write_bytes(out)
    print(len(files),'sets',sum(map(len,original.values())),'ordered entries',len(raw)-len(out),'bytes deferred')
if __name__=='__main__': split(Path(sys.argv[1]))
