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
for path,expected in {
        'modules/scalc/ui/dataformfragment.ui': {'entry','label'},
        'modules/scalc/ui/conditionalentry.ui': {'border'},
        'modules/swriter/ui/toxentrywidget.ui': {'entry'},
        'modules/swriter/ui/toxbuttonwidget.ui': {'button'},
        'cui/ui/picknumberingpage.ui': {'PickNumberingPage'},
        'cui/ui/pickoutlinepage.ui': {'PickOutlinePage'},
        'sfx/ui/descriptioninfopage.ui': {'DescriptionInfoPage'},
        'svx/ui/redlinecontrol.ui': {'tabcontrol'},
        'sfx/ui/tabbutton.ui': {'button'},
}.items():
    document=ET.parse(Path(sys.argv[1])/path)
    roots={obj.get('id') for obj in document.findall('./object')}
    if not expected<=roots:
        raise ValueError(('review embedded form',path,roots))
model=(here/'owned251.hxx').read_text()
container=(here/'page-owned251.inc').read_text()
code=r"""
#include <cassert>
#include <algorithm>
#include <map>
#include <memory>
#include <string>
#include <vector>
enum { PAGE251, GROUPBOX251, FORMRELAYOUT251, WREMOUNT251 };
static int requests=0;
static int request(void*,int op) {assert(op==WREMOUNT251);++requests;return 1;}
static void fail251(int,int,const char*) {assert(false);}
struct FormModel251;
struct Part251 {
    std::u16string type;
    int operate(int op){assert(op==FORMRELAYOUT251);++requests;return 1;}
    int kind=-1;
    Part251* logicalParent=nullptr;
    std::weak_ptr<FormModel251> content;
};
struct FormModel251 {
    std::weak_ptr<FormModel251> inlineOwner;
    std::weak_ptr<FormModel251> pageOwner;
    Part251* pageHost=nullptr;
#include "fragment-model251.inc"
    std::vector<int> children;
    auto& children251(Part251&) {return children;}
    int file=0,dialogId=0;
    bool panelsChanged=false,popup=false,running=false,inlinePanel=false;
    void queuePanel251() {++requests;}
    struct {void* session=nullptr;int (*invoke)(void*,int)=request;} window;
    Part251 top;
    Part251* find(int){return &top;}
""" + model[model.index('    struct MountedPage {'):model.index('    bool mountPage(Part251& host)')] + model[model.index('    bool mounted251() const'):model.index('#include "message-model251.inc"')] + r"""
};
struct Peer {virtual bool detachPage251(FormModel251*,Part251*)=0;};
struct Container : Peer {
    Container(Part251& p,std::shared_ptr<FormModel251> m):part(p),model(m){}
    Part251& part;
    std::shared_ptr<FormModel251> model;
""" + container + r"""
};
int main(){
    {
        auto host=std::make_shared<FormModel251>(), popup=std::make_shared<FormModel251>();
        host->inlinePanel=true;host->inlineOwner=host;host->top.kind=GROUPBOX251;
        popup->popup=true;
        Part251 content{u"GtkGrid",-1,&popup->top};
        auto move=[&](bool attach){
            return host->lendPopup251(host->top,popup,popup->top,content,attach);
        };
        assert(!move(true));
        popup->children.push_back(1);
        for(int i=0;i<2;++i) {
            assert(move(true) && !move(true));
            assert(host->top.content.lock()==popup && popup->pageHost==&host->top);
            popup->layoutChanged251();
            assert(move(false) && !move(false));
            assert(host->top.content.expired() && !popup->pageHost && popup->pageOwner.expired());
        }
        assert(requests==6);
        requests=0;
    }
    {
        FormModel251 panel;
        panel.inlinePanel=true;
        int before=requests;
        panel.layoutChanged251();
        assert(panel.panelsChanged && requests==before+1);
        requests=before;
    }
    auto outer=std::make_shared<FormModel251>();
    Part251 parent,box{u"GtkBox",-1,&parent};
    {
        Part251 grid{u"GtkGrid"},field{u"GtkEntry"},nested{u"GtkLabel",-1,&field};
        auto add=[&](size_t first,size_t end) {
            auto m=std::make_shared<FormModel251>();
            m->pageOwner=outer;m->pageHost=&grid;m->fragment=true;
            outer->attachFragment251(grid,m);
            outer->mounted.push_back({m,first,end});
            return m;
        };
        auto a=add(2,4),empty=add(4,4),b=add(4,6);
        assert(outer->fragments->count(&grid)==3);
        assert(a->fragmentChild251(outer.get(),grid,field));
        assert(!a->fragmentChild251(outer.get(),box,field));
        assert(!a->fragmentChild251(outer.get(),grid,nested));
        assert(&outer->rowModel(1)==outer.get() && &outer->rowModel(2)==a.get());
        assert(&outer->rowModel(3)==a.get() && &outer->rowModel(4)==b.get());
        assert(&outer->rowModel(6)==outer.get());
        empty->releaseBuilder251();
        assert(outer->fragments->count(&grid)==2);
        outer->window.session=outer.get();
        a->releaseBuilder251();
        assert(requests==1 && !a->pageHost && outer->fragments->count(&grid)==1);
        assert(outer->fragments->begin()->second.lock()==b);
        assert(&outer->rowModel(2)==a.get());
        a->releaseBuilder251();
        assert(requests==1);
        b->releaseBuilder251();
        assert(requests==2 && !outer->fragments);
        outer->mounted.clear();
        outer->window.session=nullptr;outer->panelsChanged=false;requests=0;
    }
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
    first->layoutChanged251();
    assert(!requests && !outer->panelsChanged);
    outer->window.session=outer.get();
    for(int i=1;i<5;++i) {
        auto next=bind();
        Container old{root,first};
        assert(!old.detachPage251(next.get(),&box));
        assert(!old.detachPage251(outer.get(),&parent));
        assert(old.detachPage251(outer.get(),&box));
        assert(!old.detachPage251(outer.get(),&box));
        first->releasePanel251();
        assert(!requests && !outer->panelsChanged && box.content.lock()==next);
        first=next;
    }
    Container active{root,first};
    assert(active.detachPage251(outer.get(),&box));
    first->releasePanel251();
    assert(requests==1 && outer->panelsChanged && box.content.expired());
    box.kind=PAGE251;
    auto fixed=bind();
    fixed->releasePanel251();
    assert(box.content.lock()==fixed && requests==1);
    fixed->layoutChanged251();
    assert(requests==2 && fixed->panelsChanged);
    outer->window.session=nullptr;
    outer->popup=outer->running=true;
    fixed->layoutChanged251();
    assert(requests==3);
    box.kind=GROUPBOX251;
    container.model.reset();
    outer.reset();
    fixed->releasePanel251();
}
"""
with tempfile.TemporaryDirectory() as temp:
    exe=Path(temp)/'nested'
    subprocess.run(['c++','-std=c++20','-Wall','-Werror','-I',here,'-x','c++','-','-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('Area slot, five panel roots, replacement, independent fragments, row routing and detach checked')
