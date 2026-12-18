"""Stage independent default sets and generate matching configmgr hooks."""
from pathlib import Path
import re, sys, xml.etree.ElementTree as ET
from copy import deepcopy

groups = {
    'org.openoffice.Office.UI.Controller': ('Registered/PopupMenu', 'Registered/ToolBar', 'Registered/StatusBar'),
    'org.openoffice.VCL': ('DefaultFonts', 'FontSubstitutions'),
}
trees = ('org.openoffice.Office.BasicIDE', 'org.openoffice.Office.Calc',
         'org.openoffice.Office.FormWizard', 'org.openoffice.Office.ExtensionManager',
         'org.openoffice.Office.UI.GenericCategories', 'org.openoffice.Office.Histories')
ns = '{http://openoffice.org/2001/registry}'
def filename(key, path):
    return key + '.' + path.replace('/', '.') + '.set251'

def placeholder(node):
    return (node.tag == ns+'component-data' and len(node)==0
            and not (node.text or '').strip()
            and set(node.attrib)=={ns+'package', ns+'name'}
            and node.get(ns+'package')+'.'+node.get(ns+'name') in trees)

def strip_placeholders(p):
    # Even an empty overlay does a component lookup and forces pending defaults.
    raw = p.read_bytes()
    def check(m):
        node = ET.fromstring(b'<root xmlns:oor="http://openoffice.org/2001/registry">'+m[0]+b'</root>')[0]
        return b'' if placeholder(node) else m[0]
    out = re.sub(rb'<oor:component-data\b[^>]*?/>',check,raw)
    if out != raw:
        expected = [ET.tostring(n) for n in ET.fromstring(raw) if not placeholder(n)]
        assert expected == [ET.tostring(n) for n in ET.fromstring(out)]
        p.write_bytes(out)

def stage(root):
    p = root / 'main.xcd'
    raw = p.read_bytes()
    header = re.search(rb'<oor:data\b[^>]*>', raw)[0].split(b' ', 1)[1][:-1]
    outputs = {}
    def extract(m):
        if b'xmlns:oor=' in m[0].split(b'>',1)[0]:
            return m[0]
        doc = m[0].replace(b'<oor:component-data', b'<oor:component-data '+header, 1)
        n = ET.fromstring(doc)
        k = n.get(ns+'package') + '.' + n.get(ns+'name')
        if not len(n) or k not in (*groups, *trees):
            return m[0]
        if k in trees:
            assert k+'.optional' not in outputs
            outputs[k+'.optional'] = doc
            return b''
        # Preserve namespace declarations and QName-valued attributes exactly.
        spans = {}
        for path in groups[k]:
            leaf = path.split('/')[-1]
            found = re.search(rb'<node oor:name="'+leaf.encode()+rb'">', doc)
            assert found, path
            depth = 1
            for token in re.finditer(rb'</?node\b[^>]*>', doc[found.end():]):
                depth += -1 if token[0].startswith(b'</') else 0 if token[0].endswith(b'/>') else 1
                if depth == 0:
                    spans[path] = (found.start(), found.end()+token.end())
                    break
        assert len(spans)==len(groups[k])
        rebuilt = deepcopy(n)
        parent = rebuilt[0] if '/' in groups[k][0] else rebuilt
        parent[:] = []
        for path in groups[k]:
            part = doc
            for other,(a,b) in sorted(spans.items(),key=lambda x:-x[1][0]):
                if other != path:
                    part = part[:a]+part[b:]
            node = ET.fromstring(part)
            for segment in path.split('/'):
                assert len(node)==1 and node[0].get(ns+'name')==segment
                node = node[0]
            parent.append(node)
            assert filename(k,path) not in outputs
            outputs[filename(k,path)] = part
        assert ET.tostring(n)==ET.tostring(rebuilt)
        return b''
    out = re.sub(rb'<oor:component-data\b[^>]*?(?:/>|>.*?</oor:component-data>)',extract,raw,flags=re.S)
    assert len(outputs)==len(trees)+sum(map(len,groups.values()))
    assert not any((root/f).exists() for f in outputs)
    ET.fromstring(out)
    for f,b in outputs.items():
        (root/f).write_bytes(b)
        print(f,len(b))
    p.write_bytes(out)
    for overlay in (root/"res").glob("*.xcd"):
        strip_placeholders(overlay)

def generate(root):
    p = root/'components.cxx'
    s = p.read_text()
    anchor='key=="org.openoffice.Office.UI.Effects"'
    assert s.count(anchor)==1
    s=s.replace(anchor,anchor+''.join(' || key=="'+k+'"' for k in trees))
    anchor='if (st.getFileName()=="accelerators.keys251")'
    assert s.count(anchor)==1
    blocks=[]
    for k,paths in groups.items():
        for path in paths:
            blocks.append('if (st.getFileName()=="'+filename(k,path)+'") {')
            blocks.append('    auto node=data_.resolvePathRepresentation(u"/'+k+'/'+path+'"_ustr,nullptr,nullptr,nullptr);')
            blocks.append('    if (!node.is() || node->kind()!=Node::KIND_SET) throw css::uno::RuntimeException("missing set "+st.getFileName());')
            blocks.append('    static_cast<SetNode*>(node.get())->deferKeys251(&data_,st.getFileURL(),layer+1);')
            blocks.append('} else')
    s=s.replace(anchor,'\n            '.join(blocks+[anchor]))
    p.write_text(s)
if __name__=='__main__':
    {'stage':stage,'generate':generate}[sys.argv[1]](Path(sys.argv[2]))
