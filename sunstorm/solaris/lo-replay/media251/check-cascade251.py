# SPDX-License-Identifier: MPL-2.0
"""Compile the actual Motif command model and exercise nested index ownership."""
from pathlib import Path
import subprocess
import tempfile
import json
import sys
from xml.etree import ElementTree as ET

root=Path(__file__).resolve().parent
xml=Path(sys.argv[1])
bindings=set()
fixture=[]
roots=[]
excluded=[]
def quote(value):
    return 'u'+json.dumps(value)
def collect(menu):
    children=menu.findall('./child/object')
    index=len(fixture)
    fixture.extend([None]*len(children))
    for i,child in enumerate(children):
        sub=child.findall('./child/object[@class="GtkMenu"]')
        assert len(sub)<=1
        first,count=collect(sub[0]) if sub else (-1,0)
        attrs=child.findall('accelerator')
        assert len(attrs)<=1
        acc=attrs[0].attrib if attrs else {}
        fixture[index+i]=(child.get('id',''),child.attrib['class'],acc.get('key',''),
                          acc.get('modifiers',''),first,count)
    return index,len(children)
for f in sorted(xml.rglob('*.ui')):
    tree=ET.parse(f)
    for menu in tree.findall('./object[@class="GtkMenu"]'):
        if f.name.startswith('notebookbar'):
            excluded.append(str(f.relative_to(xml)))
            continue
        roots.append(collect(menu))
    for node in tree.findall('.//object[@class="GtkMenu"]//accelerator'):
        assert node.get('signal')=='activate'
        bindings.add((node.attrib['key'],node.get('modifiers','')))
assert bindings and roots and fixture
test=r'''
#include <algorithm>
#include <cassert>
#include <climits>
#include <memory>
#include <string>
#include <map>
#include <vector>
#include "form251.h"
struct OUString : std::u16string {
    using std::u16string::u16string;
    bool isEmpty() const {return empty();}
};
OUString operator""_ustr(const char16_t* p,size_t n){return {p,n};}
struct OString : std::string {
    const char* getStr() const {return c_str();}
};
int osl_getThreadTextEncoding(){return 0;}
OString OUStringToOString(const OUString& s,int){OString r;r.assign(s.begin(),s.end());return r;}
OUString OStringToOUString(const OString& s,int){return {s.begin(),s.end()};}
using FormProperties251=std::map<OUString,OUString>;
const OUString& property251(const FormProperties251& props,const OUString& key) {
    static const OUString empty;
    auto i=props.find(key);
    return i==props.end()?empty:i->second;
}
namespace BuilderUtils { OUString convertMnemonicMarkup(const OUString& x){return x;} }
namespace vcl { enum class ImageType {Small,Size26,Size32}; }
struct Bitmap {bool IsEmpty(){return true;}};
struct Surface251 {
    OUString name; Bitmap bitmap; canvas251 callbacks{};
    bool fit=false,mirror=false;
    bool prepare(layout251&){return false;}
};
struct MotifNode251 {OUString id,type; FormProperties251 props,atk; MotifNode251* parent;};
#include "commands-owned251.hxx"
// Test ownership and command identity independently of locale and artwork.
// Controllers populate some captions dynamically. Do not infer visible UI.
struct Row {
    const char16_t *id,*kind,*key,*mods;
    int child,count;
};
const Row rows[]={
'''
for row in fixture:
    test+='    {'+','.join([*map(quote,row[:4]),*map(str,row[4:])])+'},\n'
test+=r'''
};
void load(Commands251& model,int offset,int count) {
    for(int i=offset;i<offset+count;++i) {
        const Row& r=rows[i];
        MotifNode251 n{r.id,r.kind,{{u"label",u"caption"}},{},nullptr};
        assert(model.read(n));
        auto& e=model.entries.back();
        if(*r.key) assert(e.bind251({{u"sst-key",r.key},{u"sst-mods",r.mods}}));
        if(r.child>=0) {
            e.sub=std::make_shared<Commands251>();
            load(*e.sub,r.child,r.count);
        }
    }
}
int validate(Commands251& root, Commands251& model,int offset,int count,int start) {
    assert(model.first==start && int(model.wire.size())==count);
    int next=start+count;
    for(int i=0;i<count;++i) {
        const auto& row=rows[i+offset];
        auto& w=model.wire[i];
        assert(w.base==start && w.child_count==row.count);
        if(*row.key) assert(w.accelerator && w.shortcut);
        auto& e=model.entries[i];
        if(*row.id) assert(root.find(OUString(row.id))==&e);
        if(row.child>=0) {
            assert(!root.choose(start+i) && w.children==e.sub->wire.data());
            if(row.count==0) assert(!w.enabled);
            next=validate(root,*e.sub,row.child,row.count,next);
        } else if(std::u16string_view(row.kind)==u"GtkSeparatorMenuItem") {
            assert(!root.choose(start+i));
        } else {
            assert(root.choose(start+i) && root.selectedId==OUString(row.id));
            e.enabled=false;assert(!root.choose(start+i));e.enabled=true;
            e.visible=false;assert(!root.choose(start+i));e.visible=true;
        }
    }
    assert(model.limit==next);
    return next;
}
void exercise(int offset,int count){
    Commands251 model;
    load(model,offset,count);
    assert(model.pack());
    int end=validate(model,model,offset,count,0);
    assert(!model.choose(end));
    // Empty controller-owned menus must have no action until populated.
    // Add and remove a temporary entry, then check every sibling again.
    for(auto& e:model.entries) {
        if(!e.sub || !e.sub->entries.empty()) continue;
        e.sub->add(-1,u"dynamic",u"Item",0);
        assert(model.pack() && model.choose(e.sub->first) && model.selectedId==u"dynamic");
        model.erase(u"dynamic");
        assert(e.sub->entries.empty() && model.pack());
        assert(validate(model,model,offset,count,0)==end);
    }
}
int main(){
    Commands251 parent;
    auto a=std::make_shared<Commands251>();
    auto b=std::make_shared<Commands251>();
    auto c=std::make_shared<Commands251>();
    parent.add(-1,u"a",u"First",0).sub=a;
    parent.add(-1,u"b",u"Second",0).sub=b;
    parent.add(-1,u"root",u"Top",0);
    a->add(-1,u"nested",u"Third",0).sub=c;
    c->add(-1,u"check",u"Check",2);
    b->add(-1,u"x",u"X",3).active=true;
    b->add(-1,u"y",u"Y",3);
    assert(parent.contains251(c.get()) && a->contains251(c.get()) && !b->contains251(c.get()));
    auto posted=std::make_shared<int>(0);
    parent.trackMenu251(posted);
    assert(!*posted);
    c->cancelMenu251();
    assert(*posted);
    Commands251 tools;
    auto link=std::make_shared<ToolPopup251>();
    tools.add(-1,u"first",u"First",0).popup=link;
    tools.add(0,u"inserted",u"Inserted",0);
    tools.at(1)->id=u"renamed";
    assert(tools.toolIndex251(link)==1 && tools.tool251(u"renamed")->popup==link);
    tools.erase(u"renamed");
    assert(tools.toolIndex251(link)==-1);
    assert(!parent.tool251(u"check") && parent.find(u"check"));
    assert(parent.pack() && parent.limit==7);
    assert(!parent.choose(-1) && !parent.choose(7) && !parent.choose(0) && !parent.choose(3));
    assert(parent.choose(2) && parent.selectedId==u"root");
    assert(parent.choose(4) && parent.selectedId==u"check" && parent.selected==-1 && c->entries[0].active);
    parent.entries[0].visible=false;
    assert(!parent.choose(4));
    parent.entries[0].visible=true;
    a->entries[0].enabled=false;
    assert(!parent.choose(4));
    assert(parent.choose(6) && parent.selectedId==u"y");
    assert(!b->entries[0].active && b->entries[1].active);
    assert(parent.find(u"x")==&b->entries[0]);
    parent.find(u"y")->visible=false;
    assert(!parent.choose(6));
    parent.find(u"y")->visible=true;
    parent.erase(u"x");
    assert(!parent.find(u"x") && parent.entries.size()==3 && b->entries.size()==1);
    assert(parent.pack() && !parent.choose(6) && parent.choose(5) && parent.selectedId==u"y");
    assert(!b->entries[0].bind251({{u"sst-key",u"unsupported"}}));
'''
for offset,count in roots:
    test+=f'    exercise({offset},{count});\n'
for key,mods in sorted(bindings):
    test+='    assert(b->entries[0].bind251({{u"sst-key",u'+json.dumps(key)+'},{u"sst-mods",u'+json.dumps(mods)+'}}));\n'
    test+='    assert(parent.pack() && b->wire[0].shortcut && b->wire[0].accelerator);\n'
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'cascade'
    subprocess.run(['c++','-std=c++20','-I',root,'-fsanitize=address,undefined',
                    '-x','c++','-','-o',exe],input=test+'}\n',text=True,check=True)
    subprocess.run([exe],check=True)
print('checked',len(roots),'roots,',len(fixture),'rows,',sum(r[4]>=0 for r in fixture),
      'cascades and',len(bindings),'key combinations. Notebookbar roots excluded:',len(excluded))
