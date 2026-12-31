# SPDX-License-Identifier: MPL-2.0
"""Exercise position hints, missing properties, system changes and call decoding."""
from pathlib import Path
import os
import runpy
import struct
import subprocess
import tempfile

here = Path(__file__).resolve().parent
properties = runpy.run_path(str(here/'export-properties251.py'))
locale = runpy.run_path(str(here/'break-key251.py'))
calls = runpy.run_path(str(here.parent/'ss2-16/save-profile251.py'))
for address, target in [(0x1234,0x2348),(0xc1230000,0xc1100000),(0xfffffffc,0x00000020)]:
    op = 0x40000000 | (((target-address)//4) & 0x3fffffff)
    block = struct.pack('>II',op,0x01000000)
    assert calls['call_site'](block,address) == (address,target)
    assert calls['call_site'](block[:4],address) is None
    assert calls['call_site'](block,address+1) is None
assert calls['call_site'](struct.pack('>II',0x81c7e008,0x01000000),0x100) is None

code = r'''
#include <algorithm>
#include <cassert>
#include <cstring>
#include <cstdint>
#include <string>
#include <vector>
using sal_uInt16 = uint16_t;
using sal_Int16 = int16_t;
using sal_Int32 = int32_t;
using OUString = std::u16string;
namespace beans {
struct SetPropertyTolerantFailed { OUString Name; sal_Int16 Result; };
}
namespace uno {
static unsigned growth=0;
template<class T> struct Sequence {
    std::vector<T> v;
    sal_Int32 getLength() const { return v.size(); }
    T* getArray() { return v.data(); }
    void realloc(sal_Int32 n) {
        if (n>getLength()) ++growth;
        v.resize(n);
    }
};
}
struct SfxItemPropertyMapEntry { OUString aName; int value; };
struct SfxItemPropertyMap {
    std::vector<const SfxItemPropertyMapEntry*> entries;
    const auto& getPropertyEntries() const {return entries;}
    const auto* getByName(const OUString& key) const {
        auto it=std::find_if(entries.begin(),entries.end(),[&](auto p){return p->aName==key;});
        return it==entries.end()?nullptr:*it;
    }
};
''' + properties['plan'] + properties['capacity'] + properties['failures'] + locale['character'] + r'''
struct Sequence {
    std::vector<int> v;
    int requests=0;
    sal_Int32 getLength() const {return v.size();}
    void realloc(int n) {assert(n>getLength()); v.resize(n);}
    int* getArray() {++requests;return v.data();}
};
struct Installed {
    std::string bytes;
    const char* getStr() const {return bytes.data();}
    int getLength() const {return bytes.size();}
};
struct Text {int pData;};
struct Value {bool mpBreakIterator; Text maICUText;};
struct Iterator {Value* mpValue; Installed maBIMapKey;};
constexpr int LOAD_CHARACTER_BREAKITERATOR=0;
bool hit(Iterator* icuBI,Text rText,const char* rule,int rBreakType=0,int nWordType=0) {
    struct {int length; char bytes[64];} previous{5,"en-US;char;3;0;0"};
    int breakType=3;
    auto run=[&](bool& missed) {
''' + locale['same_text'] + r'''
        missed=true;
    };
    bool missed=false;
    run(missed);
    return !missed;
}
constexpr int LANGUAGE_SYSTEM=0;
int configured=1, conversions=0;
struct MsLangId { static int getRealLanguage(int) {return configured;} };
struct StackString64 {
    char bytes[64]{};
    int n=0;
    int getLength() const {return n;}
    void setLength(int size) {n=size;}
    char* getMutableStr() {return bytes;}
};
struct Locale {
    struct { bool empty; bool isEmpty() const {return empty;} } Language;
    std::string tag;
};
struct LanguageTag {
    static void convertToBcp47(StackString64& b,const Locale& loc) {
        ++conversions;
        std::string tag=loc.Language.empty?(configured==1?"en-US":"zh-Hant-TW"):loc.tag;
        std::memcpy(b.bytes,tag.data(),tag.size());
        b.n=tag.size();
    }
};
std::string key(const Locale& rLocale) {
    StackString64 aKeyBuf;
''' + locale['resolve'] + r'''
    return {aKeyBuf.bytes,static_cast<size_t>(aKeyBuf.n)};
}
int main() {
    for(int n:{0,1,3,4,5,9,128,513}) {
        for(int stride:{0,1,2,7}) {
            uno::growth=0;
            PropertyFailures251 failed(n);
            for(int i=0;i<n;++i) {
                if (stride && i%stride==0)
                    failed.add(i%2 ? u"missing" : u"veto",i);
            }
            auto entries=failed.finish();
            int count=stride ? (n+stride-1)/stride : 0;
            assert(entries.getLength()==count && uno::growth<=9);
            assert((uno::growth==0)==(count==0));
            for(int j=0;j<count;++j) {
                assert(entries.v[j].Name==((j*stride)%2 ? u"missing" : u"veto"));
                assert(entries.v[j].Result==j*stride);
            }
        }
    }
    Value live{true,{10}};
    Iterator bi{&live,{"en-US;char;3;0;0"}};
    assert(hit(&bi,{10},characterRule251));
    assert(!hit(&bi,{11},characterRule251) && !hit(&bi,{10},"word") && !hit(&bi,{10},nullptr));
    assert(!hit(&bi,{10},characterRule251,1) && !hit(&bi,{10},characterRule251,0,2));
    for(auto& c:bi.maBIMapKey.bytes) {
        c^=1; assert(!hit(&bi,{10},characterRule251)); c^=1;
    }
    live.mpBreakIterator=false;
    assert(!hit(&bi,{10},characterRule251));
    bi.mpValue=nullptr;
    assert(!hit(&bi,{10},characterRule251));
    for(int limit:{1,3,4,5,8,9,255,512,513}) {
        for(bool dense:{false,true}) {
            Sequence seq;
            if(dense) seq.realloc(limit);
            int* data=dense?seq.getArray():nullptr;
            for(int i=0;i<limit;++i) {
                for(int pass=0;pass<3;++pass)
                    outputSlot251(seq,data,i,limit)=i;
                assert(seq.getLength()<=limit);
            }
            for(int i=0;i<limit;++i) assert(seq.v[i]==i);
            assert(seq.requests<=(dense?1:9));
        }
    }
    SfxItemPropertyMapEntry a{u"Alpha",1},b{u"Alphabeta",2}, c{u"\u3000",3},other{u"Alpha",9};
    SfxItemPropertyMap first{{&a,&b,&c}}, second{{&other,&c}}, none;
    PropertyPlan251 plan;
    for(auto i:{0u,1u,255u,256u,511u,512u,2048u})
        for(auto* map:{&first,&second,&none,&first})
            for(auto name:{u"",u"A",u"Alpha",u"Alphabeta",u"Alphabeta",u"\u3000",u"missing"})
                assert(plan.resolve(*map,i,name)==map->getByName(name));
    a.value=5;
    assert(plan.resolve(first,0,a.aName)->value==5);
    const Locale system{{true},""}, explicitTag{{false},"ja-JP"};
    for(int i=0;i<10000;++i) assert(key(system)=="en-US");
    assert(conversions==1);
    configured=2;
    assert(key(system)=="zh-Hant-TW");
    assert(key(explicitTag)=="ja-JP");
    assert(key(system)=="zh-Hant-TW");
    configured=1;
    assert(key(system)=="en-US" && conversions==4);
}
'''
with tempfile.TemporaryDirectory() as d:
    exe = Path(d)/'batches'
    subprocess.run([os.getenv('CXX','c++'),'-std=c++20','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('SPARC direct calls, changing property maps and system-language keys passed')
