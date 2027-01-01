# SPDX-License-Identifier: MPL-2.0
"""Run the actual option packer against the shipped language table in a C locale."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

here=Path(__file__).resolve().parent
lang=(Path(sys.argv[1])/'svtools/inc/langtab.hrc').read_text()
labels=re.findall(r'NC_\("STR_ARR_SVT_LANGUAGE_TABLE", "([^"]+)"\)',lang)
if len(labels)<400 or 'Juǀ’hoan' not in labels:
    raise ValueError('review language table')
code=r"""
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <iterator>
#include <map>
#include <memory>
#include <string>
#include <vector>
using sal_Int32=int;
struct OUString:std::u16string {
    using std::u16string::basic_string;
    OUString(std::u16string v):std::u16string(v){}
    bool isEmpty() const {return empty();}
    int getLength() const {return int(size());}
    const char16_t* getStr() const {return data();}
    OUString copy(int i,int n) const {return substr(i,n);}
    unsigned iterateCodePoints(int* i) const {
        unsigned a=at((*i)++);
        if(a>=0xd800 && a<0xdc00 && *i<getLength()) {
            unsigned b=at(*i);
            if(b>=0xdc00 && b<0xe000) {++*i;return 0x10000+(a-0xd800)*1024+b-0xdc00;}
        }
        return a;
    }
};
struct OString:std::string {const char* getStr() const {return c_str();}};
struct OStringBuffer {
    OString value;
    void append(char c){value.push_back(c);}
    void append(const OString& v){value+=v;}
    OString makeStringAndClear(){return std::move(value);}
};
struct layout251 {};
struct canvas251 {int width=0;};
struct Surface251 {
    OUString name;
    canvas251 callbacks;
    static inline int prepared=0;
    bool prepare(layout251){++prepared;callbacks.width=16;return !name.empty();}
};
struct combo251 {
    bool render=false;
    canvas251** icons=nullptr;
    const char *rows=nullptr,*entry=nullptr;
    int *indices=nullptr;
    int recent=0;
};
#include "combo-state251.hxx"
struct Edit {int limit=0;};
struct Option {OUString m_sItem;};
struct Part251 {
    ComboState251* combo;
    Edit* edit;
    std::vector<Option> options;
    OUString text;
    OString bytes;
    bool enabled=true,optionsChanged=true,mask=false;
    int choice=-1;
};
struct item251 {int kind,enabled,choice,count;const char* data;int flags;};
enum {COMBO251,COMBO_ROWS251};
static bool encode(const OUString& text,OString& bytes) {
    if(std::any_of(text.begin(),text.end(),[](auto c){return !c || c>127;})) return false;
    bytes.assign(text.begin(),text.end());
    return true;
}
static bool controlText251(const Part251&,const OUString& v,OString& bytes){return encode(v,bytes);}
#include "combo-pack251.inc"
int main() {
    Edit edit;
    ComboState251 c;
    Part251 p{};
    p.combo=&c;p.edit=&edit;
    item251 item{};
    int named=-1;
    for(const auto* label:{LABELS251}) {
        int pos=int(p.options.size());
        if(OUString(label)==u"Juǀ’hoan") named=pos;
        auto first=c.art.empty()?nullptr:&*c.art.begin();
        c.shiftArt(pos,1);
        if(first) assert(first==&*c.art.begin());
        auto icon=c.namedArt(pos,u"svx/res/notcheck.png");
        c.art.emplace(pos,icon);
        p.options.push_back({label});
    }
    assert(named>=0 && !encode(p.options[named].m_sItem,c.current));
    c.recent.push_back(p.options[named].m_sItem);
    c.cuts.push_back(1);
    p.choice=named;p.text=p.options[named].m_sItem;
    assert(packCombo251(p,item));
    assert(Surface251::prepared==1 && c.wire.recent==1);
    assert(c.indices[0]==named && c.indices[2]==-1 && c.indices[named+2]==named);
    assert(item.choice==named && item.count==int(p.options.size())+2);
    assert(c.current=="Ju[U+01C0][U+2019]hoan" && c.current==c.wire.rows);
    assert(p.text==u"Juǀ’hoan" && c.toDisplay(3)==10 && c.toModel(10)==3);
    assert(c.toModel(5)==2 && c.toDisplay(p.text.getLength())==int(c.current.size()));
    assert(!comboEntry251(p,p.text,-1));
    assert(!comboEntry251(p,u"/tmp/Éwé",named));
    assert(comboEntry251(p,u"English",-1) && c.positions.empty());
    OString result;
    assert(optionLabel251(u"\U0001f600",result,nullptr) && result=="[U+1F600]");
    assert(!optionLabel251(OUString(u"x\0y",3),result,nullptr));
    assert(!optionLabel251(OUString(1,char16_t(0xd800)),result,nullptr));
    auto before=c.art.at(1);
    c.shiftArt(1,1);
    assert(!c.art.count(1) && c.art.at(2)==before);
    c.art[1]=c.namedArt(1,u"svx/res/lngcheck.png");
    assert(c.art[1]!=before);
    c.shiftArt(1,-1);
    assert(c.art.at(1)==before && c.art.size()==p.options.size());
}
"""
code=code.replace('LABELS251',','.join('u'+json.dumps(v,ensure_ascii=False) for v in labels))
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'options'
    subprocess.run(['c++','-std=c++20','-Wall','-Werror','-fsanitize=address,undefined',
                    '-I'+str(here),'-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print(len(labels),'language captions, selection offsets, icon sharing and index changes verified')
