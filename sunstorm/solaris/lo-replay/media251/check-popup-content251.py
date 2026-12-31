# SPDX-License-Identifier: MPL-2.0
"""Check the generated toolbar popup content lookup against shipped layouts."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

generated,ui=map(Path,sys.argv[1:])
code=generated.read_text()
start=code.index('std::unique_ptr<Container> weld_container(const OUString& id) override {')
method=code[start:code.index('\n    }',start)+6].replace(' override','')
cases=[]
files=set()
for path in sorted(ui.rglob('*.ui')):
    for root in ET.parse(path).findall("object[@class='GtkPopover']"):
        child,=root.findall('child/object')
        kind=child.get('class')
        name=child.get('id','')
        assert kind in ('GtkBox','GtkGrid','GtkFrame') and '"' not in name
        cases.append(f'probe(u"{kind}",u"{name}");')
        files.add(path.name)
assert {'linewindow.ui','datewindow.ui','floatinglineproperty.ui'}<=files
source=r"""
#include <cassert>
#include <memory>
#include <deque>
#include <string>
using OUString=std::u16string;
struct Part {OUString type,id;Part *logicalParent;};
struct Model {
    OUString file,dialogId=u"root";
    bool popup=true;
    std::deque<Part> parts;
    Part* find(const OUString& id) {
        for(auto& p:parts) if(p.id==id) return &p;
        return nullptr;
    }
};
struct Container {
    Part* value;
    Container(Model*,Part& p):value(&p){}
};
using OwnedContainer251=Container;
[[noreturn]] void fail251(const OUString&,const OUString& id,const char*) {throw id;}
struct Builder {
    Model* model;
""" + method + r"""
};
void probe(OUString type,OUString name) {
    Model m;
    Builder b{&m};
    auto& root=m.parts.emplace_back(u"GtkPopover",u"root",nullptr);
    auto reject=[&](OUString id) {
        try {b.weld_container(id);assert(false);}catch(const OUString& e){assert(e==id);}
    };
    reject(u"container");
    auto& child=m.parts.emplace_back(type,name,&root);
    m.parts.emplace_back(u"GtkBox",u"nested",&child);
    assert(b.weld_container(u"container")->value==&child);
    if(!name.empty()) assert(b.weld_container(name)->value==&child);
    reject(u"missing");
    child.type=u"GtkButton";
    reject(u"container");
    child.type=type;
    child.id=u"another";
    m.popup=false;
    reject(u"container");
    m.popup=true;
    m.parts.emplace_back(u"GtkBox",u"other",&root);
    reject(u"container");
}
int main(){
""" + '\n'.join(cases)+'\n}\n'
with TemporaryDirectory() as tmp:
    exe=Path(tmp)/'probe'
    subprocess.run(['c++','-std=c++20','-Wall','-Werror','-x','c++','-','-o',exe],
                   input=source,text=True,check=True)
    subprocess.run([exe],check=True)
print(len(cases),'popup layouts and missing, invalid and ambiguous content checks passed')
