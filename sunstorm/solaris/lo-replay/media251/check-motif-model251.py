# SPDX-License-Identifier: MPL-2.0
"""Compare the extracted Motif builder and status labels with the pre-461 model."""
from pathlib import Path
import sys,runpy,tempfile,subprocess
root = Path(__file__).resolve().parent
src, prior = map(Path, sys.argv[1:])
s = runpy.run_path(str(root/'selection-label251.py'))
s['check_builder'](src)
with tempfile.TemporaryDirectory() as tmp:
    altered = Path(tmp)/'include/vcl/widgetbuilder.hxx'
    altered.parent.mkdir(parents=True)
    altered.write_text((src/'include/vcl/widgetbuilder.hxx').read_text().replace(
        'BuilderBase::extractActive(aProperties)', 'readAdditionalValues(aProperties)'))
    try:
        s['check_builder'](Path(tmp))
    except ValueError:
        pass
    else:
        raise ValueError('accepted changed widget handoff')
orig=(src/s['unit']).read_text()
xml=(src/s['resource']).read_bytes()
trial=s['render'](orig,xml)
for old,data in ((orig,xml.replace(b'domain="svx"',b'domain="invalid"')),
                 (orig,xml.replace(b'id="block"',b'id="adding"')),
                 (orig.replace('case 2:', 'case 5:'),xml),(trial,xml)):
    try:
        s['render'](old,data)
    except ValueError:
        continue
    raise ValueError('accepted invalid input')
click='bool SvxSelectionModeControl::MouseButtonDown'
assert orig[orig.index(click):]==trial[trial.index(click):]
assert 'SelectionTypePopup aPop(' not in trial[:trial.index(click)]
assert 'SelectionTypePopup aPop(' in orig[:orig.index(click)]
head=r'''
#include <algorithm>
#include <cassert>
#include <iostream>
#include <map>
#include <list>
#include <deque>
#include <vector>
#include <string>
#include <string_view>
#include <memory>
#include <utility>
#include <cstdint>
using sal_uInt16=std::uint16_t;
using sal_Int32=int;
struct OUString : std::u16string {
    using std::u16string::u16string;
    bool isEmpty() const {return empty();}
};
OUString operator""_ustr(const char16_t* p,size_t n){return {p,n};}
using OString=std::string;
struct TranslateId {const char* ctx; const char8_t* msg;};
using ResHookProc=OUString(*)(const OUString&);
namespace Translate {
ResHookProc hook=nullptr;
ResHookProc GetReadStringHook(){return hook;}
}
int lang=0;
OUString SvxResId(TranslateId label){
    static const char* ids[]={"selectionmenu|standard","selectionmenu|extending","selectionmenu|adding","selectionmenu|block"};
    static const char8_t* msgs[]={u8"Standard selection",u8"Extending selection",u8"Adding selection",u8"Block selection"};
    for (int i=0;i<4;++i) if(std::string_view(ids[i])==label.ctx){
        assert(std::u8string_view(msgs[i])==label.msg);
        OUString r=lang ? u"É_t__" : u"ab_";
        r+=char16_t('0'+i);
        return r;
    }
    std::abort();
}
struct OUStringBuffer : OUString {
    OUStringBuffer(std::u16string_view s):OUString(s.data(),s.size()){}
    int getLength() const {return size();}
    void remove(int i,int n){erase(i,n);}
    OUString makeStringAndClear(){return *this;}
};
constexpr auto MNEMONIC_CHAR=u'~';
namespace BuilderUtils {
'''
builder=(src/'vcl/source/window/builder.cxx').read_text()
a=builder.index('    OUString convertMnemonicMarkup(std::u16string_view rIn)')
b=builder.index('    OUString extractCustomProperty',a)
head+=builder[a:b]+'}\n'
head+=trial[trial.index('OUString selectionLabel251('):trial.index('/// Popup menu')]
head+=r'''
std::size_t allocated=0,packedBlocks=0,packedRows=0;
template<class T> struct PackedAlloc : std::allocator<T> {
    using value_type=T;
    PackedAlloc()=default;
    template<class U> PackedAlloc(const PackedAlloc<U>&){}
    T* allocate(std::size_t n){
        ++packedBlocks;
        packedRows+=n;
        return std::allocator<T>::allocate(n);
    }
};
template<class T> struct Alloc : std::allocator<T> {
    using value_type=T;
    Alloc()=default;
    template<class U> Alloc(const Alloc<U>&){}
    T* allocate(std::size_t n){allocated+=n;return std::allocator<T>::allocate(n);}
};
using stringmap=std::map<OUString,OUString,std::less<OUString>,Alloc<std::pair<const OUString,OUString>>>;
struct BuilderBase {using stringmap=::stringmap;};
struct ComboBoxTextItem {};
using accelmap=std::map<OUString,std::pair<OUString,OUString>>;
struct Command251 {
    OUString id,label,tip,help;
    int kind=0;
    bool visible=true,enabled=true,active=false;
    OUString accessible,art;
    bool dropdown=false;
    void setArt(const OUString& value,int){art=value;}
    bool operator==(const Command251&) const =default;
};
'''
def fixture(folder,ns):
    t=(folder/'motif-builder251.hxx').read_text()
    c=(folder/'commands-owned251.hxx').read_text()
    x=t[t.index('namespace {')+11:t.index('class MotifTree251')]
    if ns=='New':
        assert x.count('std::vector<Entry> rows;')==1
        x=x.replace('std::vector<Entry> rows;', 'std::vector<Entry,PackedAlloc<Entry>> rows;')
    x+='struct Tree {using Node=MotifNode251;'
    x+=t[t.index('    std::', t.index('class MotifTree251')):t.index('    std::map<OUString,int> responses')]
    x+='bool unsupported=false;\n'
    x+=t[t.index('    Node* insertObject'):t.index('    void applyAtkProperties')]
    x+=t[t.index('    void insertMenuObject'):t.rindex('};')]+'};\n'
    x+='struct Commands251 {std::vector<Command251> entries;\n'
    x+=c[c.index('    Command251* at('):c.index('    bool pack(')]+'};\n'
    return 'namespace '+ns+' {\n'+x.replace(' override {',' {')+'}\n'
head+=fixture(prior,'Old')+fixture(root,'New')
body=(root/'owned251.hxx').read_text()
start=body.index('            auto* parentPart=')
end=body.index(';',start)+1
head+='namespace New {\n'
head+='''struct Part { int id; };
Part* resolve(MotifNode251& n, std::deque<Part>& parts) {
'''+body[start:end]+'''
    return parentPart;
}
}
'''
head+=r'''
template<class A,class B> bool same(const A& a,const B& b){
    return std::equal(a.begin(),a.end(),b.begin(),b.end(),[](const auto& l,const auto& r){
        return l.first==r.first && l.second==r.second;
    });
}
int main(){
 stringmap input{{u"b",u"second"},{u"d",u"fourth"}};
 New::FormProperties251 packed(std::move(input));
 assert(input.empty() && New::property251(packed,u"a").empty());
 packed.merge({{u"a",u"first"},{u"b",u"duplicate"},{u"z",u"last"}});
 packed.set(u"c",u"third");
 packed.set(u"z",u"end");
 assert(same(packed,stringmap{{u"a",u"first"},{u"b",u"second"},{u"c",u"third"},{u"d",u"fourth"},{u"z",u"end"}}));
 packed.replace({{u"packing",u"True"}});
 assert(!packed.count(u"a") && packed.count(u"packing"));
 packed.replace({});
 assert(packed.begin()==packed.end());
 New::Tree tree;
 std::deque<New::Part> parts;
 parts.push_back({-1}); // A pre-existing menu precedes the widget tree.
 for(int i=0;i<4096;++i) {
    auto& node=tree.nodes.emplace_back();
    node.parent=i?&tree.nodes[(i-1)/2]:nullptr;
    auto* parent=New::resolve(node,parts);
    if(!i || ((i-1)/2)%7==6) assert(!parent);
    else assert(parent && parent->id==(i-1)/2);
    if(i%7!=6){node.partIndex=parts.size();parts.push_back({i});}
 }
 for(lang=0;lang<2;++lang) for(int hook=0;hook<2;++hook) {
    Translate::hook=nullptr;
    if(hook)Translate::hook=[](const OUString& s){OUString r=s;r+=u"_x";return r;};
    for(int i=0;i<65536;++i){
        OUString expect=lang ? u"É~t_" : u"ab~";
        expect+=char16_t('0'+(i<4?i:0));
        if(hook)expect+=u"~x";
        assert(selectionLabel251(i)==expect);
    }
 }
 packedBlocks=packedRows=0;
 std::size_t before=0,after=0,retained=0;
 for(int mask=0;mask<128;++mask){
    stringmap props,atk,pango;
    if(mask&1)props[u"active"]=u"2";
    if(mask&2)props[u"visible"]=u"False";
    if(mask&4)props[u"sensitive"]=u"False";
    if(mask&8)props[u"label"]=u"_Text";
    if(mask&16)atk[u"AtkObject::accessible-name"]=u"hint";
    if(mask&32)props[u"icon-name"]=u"icon";
    if(mask&64)props[u"tooltip-text"]=u"description";
    pango[u"weight"]=u"bold";
    retained+=13*(props.size()+atk.size())+3*pango.size();
    Old::Tree old;New::Tree now;
    for(auto type:{u"GtkComboBoxText",u"GtkImage",u"GtkButton"}){
        auto x=props,y=atk,z=pango;
        allocated=0;
        auto a=old.insertObject(nullptr,type,"role",u"widget",x,z,y);
        before+=allocated;
        x=props;y=atk;z=pango;
        allocated=0;
        auto b=now.insertObject(nullptr,type,"role",u"widget",x,z,y);
        after+=allocated;
        assert(same(a->props,b->props) && same(a->pango,b->pango) && same(a->atk,b->atk) && a->role==b->role);
        assert(x.count(u"active")==props.count(u"active"));
        if(mask&1)assert(x.at(u"active")==u"2");
    }
    for(auto type:{u"GtkRadioMenuItem",u"GtkMenuItem",u"GtkToolButton",u"GtkSeparatorToolItem",u"GtkMenuToolButton",u"GtkToggleToolButton",u"GtkCheckMenuItem",u"GtkRadioToolButton",u"GtkImageMenuItem",u"GtkSeparatorMenuItem"}){
        Old::Commands251 a;New::Commands251 b;
        accelmap keys;
        auto x=props,y=atk;
        allocated=0;
        old.insertMenuObject(&old.nodes.front(),nullptr,type,u"item",x,y,keys);
        assert(a.read(old.entries.back()));
        before+=allocated;
        x=props;y=atk;
        allocated=0;
        now.insertMenuObject(&now.nodes.front(),nullptr,type,u"item",x,y,keys);
        assert(b.read(now.entries.back()));
        after+=allocated;
        assert(a.entries==b.entries && same(now.entries.back().props,props) && same(now.entries.back().atk,atk));
    }
 }
 assert(packedRows==retained && packedBlocks<retained);
 std::cout<<"Retained property allocations across fixture (508 maps vs packed arrays) "<<retained<<" -> "<<packedBlocks<<"\n";
 assert(before==10688 && after==192);
 std::cout<<"4096 parent links, 262144 selection label cases, 384 widget and 1280 command cases; map node allocations (excludes packed arrays) "<<before<<" -> "<<after<<"\n";
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'test'
    subprocess.run(['c++','-std=c++20','-Wall','-Werror','-O1','-fsanitize=address,undefined','-x','c++','-','-o',exe],input=head,text=True,check=True)
    subprocess.run([exe],check=True)
