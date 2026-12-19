"""Compare the generated Draw projection with the shipped XML and lazy loader."""
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent
recipe = runpy.run_path(str(here.parent/'draw-geometry.py'))


def original(name):
    return subprocess.check_output(['git','show','HEAD:'+name], cwd=here, text=True)


support = r'''
#include <cassert>
#include <map>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>
struct OUString : std::string {
    using std::string::string;
    double toDouble() const { return std::stod(*this); }
};
OUString operator""_ustr(const char16_t* p, size_t n) {return OUString(p,p+n);}
namespace uno { using RuntimeException=std::runtime_error; }
template<class T> struct Reference : std::shared_ptr<T> {
    Reference()=default;
    Reference(std::shared_ptr<T> p): std::shared_ptr<T>(p) {}
    bool is() const {return bool(*this);}
};
struct XNode;
struct XNamedNodeMap {
    std::map<OUString,Reference<XNode>> attrs;
    Reference<XNode> getNamedItem(OUString key) const {
        auto i=attrs.find(key);
        return i==attrs.end()? Reference<XNode>{}:i->second;
    }
};
struct Children {
    std::vector<Reference<XNode>> children;
    int getLength() const {return children.size();}
    auto item(int i) const {return children.at(i);}
};
struct XNode {
    OUString name;
    Reference<XNamedNodeMap> attrs=std::make_shared<XNamedNodeMap>();
    Children list;
    explicit XNode(OUString n):name(n){}
    auto getAttributes() const {return attrs;}
    auto getNodeName() const {return name;}
    auto getNodeValue() const {return name;}
    auto getChildNodes(){return &list;}
    void add(OUString key, OUString val){attrs->attrs[key]=std::make_shared<XNode>(val);}
    auto child(OUString n) {
        list.children.emplace_back(std::make_shared<XNode>(n));
        return list.children.back();
    }
};
'''


def sample(element, obj):
    tag = 'object-prop' if obj else 'presobj'
    parts = ['{ auto parent=std::make_shared<XNode>("entry");',
             'parent->child("#text");','parent->add("type",'+json.dumps(element.attrib['type'])+');']
    for child in element.findall(tag):
        parts.append('{ auto c=parent->child("'+tag+'");')
        for key, value in child.attrib.items():
            parts.append('c->add('+json.dumps(key)+','+json.dumps(value)+');')
        parts.append('}')
    parts.append('auto result=readGeometry251(parent,'+str(obj).lower()+');')
    parts.append('std::weak_ptr<XNode> weak=parent; parent.reset(); assert(weak.expired());')
    parts.append('assert(result.type=='+json.dumps(element.attrib['type'])+');')
    parts.append('assert(result.boxes.size()=='+str(len(element.findall(tag)))+');')
    for i, child in enumerate(element.findall(tag)):
        var = 'result.boxes['+str(i)+']'
        parts.append('assert('+var+'.page=='+json.dumps(child.get('pagekind',''))+');')
        for j, key in enumerate(('relative-height','relative-width','relative-posX','relative-posY')):
            parts.append(f'assert({var}.values[{j}]=={float(child.attrib[key])!r});')
    parts.append('}')
    return '\n'.join(parts)


with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    for name in ('sd/inc/drawdoc.hxx','sd/source/core/drawdoc.cxx','sd/source/core/sdpage.cxx'):
        (root/name).parent.mkdir(parents=True,exist_ok=True)
        (root/name).write_text(original(name))
    subprocess.run(['python3',here.parent/'draw-layout.py',root],check=True)
    for transform in (False,True):
        if transform:
            recipe['adapt'](root)
        subprocess.run(['python3',here/'check-draw-layout251.py',root],check=True)
    cases=[]
    for name in ('object','layout'):
        entries=ET.fromstring(original('sd/xml/'+name+'list.xml')).findall(name)
        assert entries
        cases.extend(sample(entry,name=='object') for entry in entries)
    cpp=support+recipe['records']+recipe['reader']+'int main(){\n'+'\n'.join(cases)+'\n}'
    subprocess.run(['c++','-std=c++20','-x','c++','-','-o',root/'check'],input=cpp,text=True,check=True)
    subprocess.run([root/'check'],check=True)
    print(len(cases),'Draw definitions, lifetime and override checks passed')
