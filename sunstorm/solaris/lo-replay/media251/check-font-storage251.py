# SPDX-License-Identifier: MPL-2.0
"""Compare localized font selection and exercise the generated ten-slot cache."""
from pathlib import Path
import runpy
import shlex
import subprocess
import sys
import tempfile

ops = runpy.run_path(str(Path(__file__).resolve().parent.parent/'font-demand.py'))
old = (Path(sys.argv[1])/ops['fonts']).read_text()
new = ops['discover'](old)


def part(text, first, stop):
    start = text.index(first)
    return text[start:text.index(stop, start)]


def wrapper(text, trial):
    tag = 'struct UiNames251' if trial else 'typedef std::pair<FcChar8*, FcChar8*> lang_and_element;'
    members = part(text, '    std::unordered_map< OString, OString > m_aFontNameToLocalized;', '\n};')
    return ('namespace '+('trial' if trial else 'base')+' {\n'
            + part(text, tag, '\nclass FontCfgWrapper') + 'struct FontCfgWrapper {\n'
            + members.replace('    CachedFontConfigFontOptions m_aCachedFontOptions;', '')
            + '\npublic: FcResult LocalizedElementFromPattern(FcPattern const*, FcChar8**, const char*, const char*);\n};\n'
            + part(text, 'FcResult FontCfgWrapper::LocalizedElementFromPattern(' if trial else
                   'namespace\n{\n    FcChar8* bestname(', 'void FontCfgWrapper::clear()') + '\n}\n')


code = r'''
#include <fontconfig/fontconfig.h>
#include <cassert>
#include <algorithm>
#include <unordered_map>
#include <vector>
#include <memory>
#include <cstring>
#include <cstdio>
#include <string>
#include <random>
using OString = std::string;
#define rtl_str_compare std::strcmp
#define OUStringToOString(x,y) (x)
#define SAL_INFO_IF(...)
struct Name:std::string { using std::string::string; std::string toAsciiLowerCase()const{return *this;} };
struct LanguageTag {
    Name getLanguage()const{return "fr";}
    Name getCountry()const{return "ca";}
};
struct SvtSysLocaleOptions { LanguageTag GetRealUILanguageTag(){return {};} };
''' + wrapper(old, False) + wrapper(new, True) + r'''
using OUString = std::string;
using FontItalic=int; using FontPitch=int; using FontWeight=int; using FontWidth=int;
using sal_Int32=int;
namespace rtl { struct OStringBuffer {
    int count=-1;
    void append(const char*){}
    void append(int n){count=n;}
}; }
struct CacheOwner {
    virtual OUString getCacheName()const=0;
    virtual bool dropCaches()=0;
    virtual void dumpState(rtl::OStringBuffer&)=0;
};
struct FontConfigFontOptions {
    FcPattern* p;
    explicit FontConfigFontOptions(FcPattern* value):p(value){}
    ~FontConfigFontOptions(){FcPatternDestroy(p);}
};
static bool fail;
#define FcPatternAddInteger(...) (fail ? FcFalse : FcPatternAddInteger(__VA_ARGS__))
''' + part(new,'struct FontOptionsKey','\n};')+'\n};\n'+part(new,'struct FcPatternDeleter','// Cache only the comparison strings') + r'''
#undef FcPatternAddInteger
int main(){
    std::mt19937 rng(570);
    const char* codes[]={"en","fr","fr-ca","it","fr-fr","de","en-us"};
    const char* names[]={"a","b","c","d","e","f","g"};
    base::FontCfgWrapper a;
    trial::FontCfgWrapper b;
    for (int step=0;step<8192;++step) {
        FcPatternUniquePtr p(FcPatternCreate());
        auto key = step%2 ? FC_FAMILY : FC_STYLE;
        auto lang = step%2 ? FC_FAMILYLANG : FC_STYLELANG;
        for(unsigned n=rng()%12;n;--n)
            assert(FcPatternAddString(p.get(),key,(const FcChar8*)names[rng()%7]));
        for(unsigned n=rng()%12;n;--n)
            assert(FcPatternAddString(p.get(),lang,(const FcChar8*)codes[rng()%7]));
        FcChar8 *left=nullptr,*right=nullptr;
        auto status = a.LocalizedElementFromPattern(p.get(),&left,key,lang);
        assert(status==b.LocalizedElementFromPattern(p.get(),&right,key,lang));
        if(status==FcResultMatch) assert(left==right);
        assert(a.m_aFontNameToLocalized==b.m_aFontNameToLocalized);
        assert(a.m_aLocalizedToCanonical==b.m_aLocalizedToCanonical);
        if(step%37==0) {a={}; b={};}
    }
    CachedFontConfigFontOptions cache;
    CacheOwner& owner=cache;
    struct Row {FontOptionsKey key;int value;};
    std::vector<Row> live;
    {
        FontOptionsKey k{"face",10,0,0,0,0};
        FcPatternUniquePtr input(FcPatternCreate());
        FcValue face;
        face.type=FcTypeFTFace;
        face.u.f=&cache;
        assert(FcPatternAdd(input.get(),FC_FT_FACE,face,FcTrue));
        assert(FcPatternAddBool(input.get(),FC_ANTIALIAS,FcFalse));
        assert(FcPatternAddBool(input.get(),FC_ANTIALIAS,FcTrue));
        auto first=cache.cache(k,input.get());
        input.reset();
        auto second=cache.lookup(k);
        assert(owner.dropCaches());
        for(auto* p : {first->p,second->p}){
            FcValue out;
            assert(FcPatternGet(p,FC_FT_FACE,0,&out)==FcResultMatch && out.type==FcTypeFTFace && out.u.f==&cache);
            FcBool aa;
            assert(FcPatternGetBool(p,FC_ANTIALIAS,0,&aa)==FcResultMatch && aa==FcFalse);
            assert(FcPatternGetBool(p,FC_HINTING,0,&aa)!=FcResultMatch);
        }
    }
    unsigned hits=0;
    for(int step=0;step<24000;++step){
        int id=rng()%24;
        FontOptionsKey key{names[id%2],id/2,0,0,0,0};
        if(id>=16){
            key.m_nFontSize=0;
            int which=(id-16)/2;
            key.m_eItalic=which==0; key.m_eWeight=which==1;
            key.m_eWidth=which==2; key.m_ePitch=which==3;
        }
        auto it=std::find_if(live.begin(),live.end(),[&](auto& row){return row.key==key;});
        if(step%301==0){
            assert(owner.dropCaches());
            live.clear();
        }else if(rng()%2){
            FcPatternUniquePtr pattern(FcPatternCreate());
            assert(FcPatternAddInteger(pattern.get(),FC_HINT_STYLE,step));
            fail=true;
            try{cache.cache(key,pattern.get());assert(false);}catch(const std::bad_alloc&){}
            fail=false;
            auto first=cache.cache(key,pattern.get());
            assert(first && first->p!=pattern.get());
            FcPatternDel(first->p,FC_HINT_STYLE);
            FcPatternDel(pattern.get(),FC_HINT_STYLE);
            if(it!=live.end())live.erase(it);
            live.insert(live.begin(),{key,step});
            if(live.size()>10)live.pop_back();
        }else{
            auto result=cache.lookup(key);
            assert(bool(result)==(it!=live.end()));
            if(result){
                ++hits;
                int actual;
                assert(FcPatternGetInteger(result->p,FC_HINT_STYLE,0,&actual)==FcResultMatch);
                assert(actual==it->value);
                FcPatternDel(result->p,FC_HINT_STYLE);
                std::rotate(live.begin(),it,it+1);
            }
        }
        rtl::OStringBuffer log;
        owner.dumpState(log);
        assert(log.count==int(live.size()));
    }
    assert(hits>3000);
    std::printf("8192 localized patterns, 24000 cache operations, %u hits\n",hits);
}
'''
with tempfile.TemporaryDirectory() as directory:
    exe = Path(directory)/'storage'
    flags = shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','fontconfig'], text=True))
    subprocess.run(['clang++','-std=c++20','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-','-o',exe,*flags],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
