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
for f in xml.rglob('*.ui'):
    for node in ET.parse(f).findall('.//object[@class="GtkMenu"]//accelerator'):
        assert node.get('signal')=='activate'
        bindings.add((node.attrib['key'],node.get('modifiers','')))
assert bindings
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
    assert(parent.pack() && parent.limit==7);
    assert(!parent.choose(-1) && !parent.choose(7) && !parent.choose(0) && !parent.choose(3));
    assert(parent.choose(2) && parent.selectedId==u"root");
    assert(parent.choose(4) && parent.selectedId==u"check" && c->entries[0].active);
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
for key,mods in sorted(bindings):
    test+='    assert(b->entries[0].bind251({{u"sst-key",u'+json.dumps(key)+'},{u"sst-mods",u'+json.dumps(mods)+'}}));\n'
    test+='    assert(parent.pack() && b->wire[0].shortcut && b->wire[0].accelerator);\n'
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'cascade'
    subprocess.run(['c++','-std=c++20','-I',root,'-fsanitize=address,undefined',
                    '-x','c++','-','-o',exe],input=test+'}\n',text=True,check=True)
    subprocess.run([exe],check=True)
print('checked nested choices and',len(bindings),'installed key combinations')
