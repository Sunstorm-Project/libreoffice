# SPDX-License-Identifier: MPL-2.0
"""Exercise the nested container and replacement lifetime used by Area."""
from pathlib import Path
from xml.etree import ElementTree as ET
import subprocess
import sys
import tempfile

here=Path(__file__).resolve().parent
cfg=Path(sys.argv[1])/'cui/ui'
host=ET.parse(cfg/'areatabpage.ui').find(".//object[@id='fillstylebox']")
if host is None or host.get('class')!='GtkBox' or host.findall('child/object'):
    raise ValueError('review Area container')
files=['colorpage','gradientpage','imagetabpage','hatchpage','patterntabpage']
for name in files:
    roots=[o for o in ET.parse(cfg/(name+'.ui')).findall('object')
           if o.get('class') in ('GtkBox','GtkGrid','GtkFrame')]
    if len(roots)!=1:
        raise ValueError(('review root',name))
model=(here/'owned251.hxx').read_text()
container=(here/'page-owned251.inc').read_text()
code=r"""
#include <cassert>
#include <memory>
#include <string>
#include <vector>
enum { PAGE251, GROUPBOX251 };
struct FormModel251;
struct Part251 {
    std::u16string type;
    int kind=-1;
    Part251* logicalParent=nullptr;
    std::weak_ptr<FormModel251> content;
};
struct FormModel251 {
    std::weak_ptr<FormModel251> pageOwner;
    Part251* pageHost=nullptr;
    std::vector<int> children;
    auto& children251(Part251&) {return children;}
""" + model[model.index('    bool panelsChanged='):model.index('#include "message-model251.inc"')] + r"""
};
struct Peer {virtual bool detachPage251(FormModel251*,Part251*)=0;};
struct Container : Peer {
    Container(Part251& p,std::shared_ptr<FormModel251> m):part(p),model(m){}
    Part251& part;
    std::shared_ptr<FormModel251> model;
""" + container + r"""
};
int main(){
    auto outer=std::make_shared<FormModel251>();
    Part251 parent,box{u"GtkBox",-1,&parent};
    Container container{box,outer};
    assert(container.pageHost251());
    outer->children.push_back(1);
    assert(!container.pageHost251());
    outer->children.clear();
    box.kind=GROUPBOX251;
    auto bind=[&]() {
        auto child=std::make_shared<FormModel251>();
        child->pageOwner=outer;
        child->pageHost=&box;
        box.content=child;
        return child;
    };
    Part251 root{u"GtkBox"};
    auto first=bind();
    for(int i=1;i<5;++i) {
        auto next=bind();
        Container old{root,first};
        assert(!old.detachPage251(next.get(),&box));
        assert(!old.detachPage251(outer.get(),&parent));
        assert(old.detachPage251(outer.get(),&box));
        assert(!old.detachPage251(outer.get(),&box));
        first->releasePanel251();
        assert(!outer->panelsChanged && box.content.lock()==next);
        first=next;
    }
    Container active{root,first};
    assert(active.detachPage251(outer.get(),&box));
    first->releasePanel251();
    assert(outer->panelsChanged && box.content.expired());
    box.kind=PAGE251;
    auto fixed=bind();
    fixed->releasePanel251();
    assert(box.content.lock()==fixed);
    box.kind=GROUPBOX251;
    container.model.reset();
    outer.reset();
    fixed->releasePanel251();
}
"""
with tempfile.TemporaryDirectory() as temp:
    exe=Path(temp)/'nested'
    subprocess.run(['c++','-std=c++20','-Wall','-Werror','-x','c++','-','-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('Area slot, five panel roots, replacement, detach and owner lifetime checked')
