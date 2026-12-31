# SPDX-License-Identifier: MPL-2.0
"""Exercise the production roadmap, setters and jump dispatch without X."""
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).resolve().parent
assistant = (here/'assistant-owned251.inc').read_text()
model = (here/'owned251.hxx').read_text()
start = model.index('        if(p.kind==RADIO251 && p.type==u"WizardStep")')
dispatch = model[start:model.index('        const int oldPage=',start)]
code = r"""
#include <algorithm>
#include <cassert>
#include <deque>
#include <memory>
#include <string>
#include <vector>
using std::size_t;
struct OUString : std::u16string {
    using std::u16string::basic_string;
    bool isEmpty() const { return empty(); }
};
OUString operator""_ustr(const char16_t* value,size_t len) {return OUString(value,len);}
enum { GROUPBOX251, RADIO251, LABEL251, REMOUNT251=9 };
struct Surface251 { OUString name; };
struct Part251 {
    OUString type,id,text,help;
    std::unique_ptr<Surface251> surface;
    std::vector<Part251*> pages;
    Part251 *parent=nullptr,*logicalParent=nullptr;
    struct {int vertical=0,value=0;} layout;
    int kind=-1;
    bool active=false,enabled=true;
};
struct Model {
#include "wizard-model251.inc"
    Part251* wizard;
    std::vector<Model*> peers;
    std::shared_ptr<int> owner;
    bool panelsChanged=false,running=true,veto=false;
    int answerOverride=-1,calls=0;
    Model* model=this;
    Part251 part;
    Model() : wizard(&part),peers{this} {
        roadmap=std::make_unique<Roadmap251>();
    }
    void layoutChanged251() {panelsChanged=true;}
    Part251* part251() {return &part;}
    bool signal_jump_page(const OUString& id) {
        ++calls;
        if(veto) return false;
        do_set_current_page(id);
        return true;
    }
    int packChanges251(int code) {return code;}
    int jump(Part251& p,int active) {
        auto& s=*this;
""" + dispatch + r"""
        return 0;
    }
""" + assistant[assistant.index('int findPage'):assistant.index('Container* append_page')].replace(' override','') + assistant[assistant.index('void set_page_side_help_id'):].replace(' override','') + r"""
};
int main() {
    Model m;
    Part251 a,b,c;
    a.id=u"a";b.id=u"b";c.id=u"c";
    m.part.pages={&a,&b,&c};
    std::vector<Part251*> rows;
    auto mount=[&] {
        rows.clear();m.panelsChanged=false;
        m.roadmap->assemble(m.part,*m.part.pages[m.get_current_page()],rows);
    };
    mount();
    assert(rows.empty() && !m.roadmap->body);
    m.set_page_side_help_id(u"steps");
    m.set_page_side_image(u"art");
    m.do_set_page_title(a.id,u"First");
    m.do_set_page_title(c.id,u"Last");
    m.do_set_page_sensitive(c.id,false);
    mount();
    assert(rows.size()==6 && rows[4]->surface->name==u"art");
    assert(rows[2]->active && rows[2]->help==u"steps" && rows[3]->id==c.id);
    assert(rows[5]==m.roadmap->body && rows[5]->parent==rows[0]);
    assert(m.jump(*rows[2],0)==1 && m.jump(*rows[3],1)==1 && !m.calls);
    m.do_set_page_sensitive(c.id,true);
    mount();
    m.veto=true;
    assert(m.jump(*rows[3],1)==1 && m.calls==1 && rows[2]->active);
    m.veto=false;
    assert(m.jump(*rows[3],1)==REMOUNT251 && m.calls==2);
    m.do_set_page_index(c.id,0);
    m.set_page_side_image(u"");
    mount();
    assert(rows.size()==5 && rows[2]->id==c.id && rows[2]->active);
    m.do_set_current_page(0);
    m.do_set_page_index(c.id,0);
    m.do_set_page_title(c.id,u"Last");
    assert(!m.panelsChanged);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'assistant'
    subprocess.run(['c++','-std=c++17','-Wall','-Werror','-I',here,'-x','c++','-','-o',binary],
                   input=code,text=True,check=True)
    subprocess.run([binary],check=True)
