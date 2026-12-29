# SPDX-License-Identifier: MPL-2.0
"""Compare the generated language selector with the linked Fontconfig provider."""
from pathlib import Path
import runpy
import shlex
import subprocess
import sys
import tempfile

ops = runpy.run_path(str(Path(__file__).resolve().parent.parent/'font-demand.py'))
original = (Path(sys.argv[1])/ops['fonts']).read_text()
candidate = ops['discover'](original)


def extract(text, name):
    pos = text.index('    '+name)
    return text[pos:text.index('\n    }',pos)+6]


for method in ('Substitute','matchFont'):
    def match(text):
        pos = text.index('PrintFontManager::'+method+'(')
        return text[pos:text.index('\n}',pos)]
    old, new = map(match,(original,candidate))
    assert new.count('if (FcPatternUniquePtr match251{pResult})') == 1
    assert new.count('match251.get()') == old.count('pSet->fonts[0]') > 0
    assert 'pSet' not in new and 'FcFontSetCreate' not in new

tags = runpy.run_path(str(Path(__file__).with_name('font-tags251.py')))
fixed = tags['specialize'](candidate)
code = r'''
#include <algorithm>
#include <iterator>
#include <fontconfig/fontconfig.h>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <memory>
#include <string>
#include <vector>
struct OString : std::string {
    using std::string::string;
    OString(std::string s):std::string(std::move(s)){}
    const char* getStr() const {return c_str();}
    bool isEmpty() const {return empty();}
    OString toAsciiLowerCase() const {
        auto s=*this;
        for(auto& c:s) if(c>='A'&&c<='Z') c+='a'-'A';
        return s;
    }
};
struct LanguageTag {
    OString full,script,language,country;
    OString getBcp47()const{return full;}
    OString getLanguageAndScript()const{return script;}
    OString getLanguage()const{return language;}
    OString getCountry()const{return country;}
};
int RTL_TEXTENCODING_UTF8;
OString OUStringToOString(OString s,int){return s;}
unsigned calls, fail, bytes;
FcStrSet* getLanguages(){
    ++calls;
    return fail==1 ? nullptr : FcGetLangs();
}
FcStrList* getList(FcStrSet* s){return fail==2 ? nullptr : FcStrListCreate(s);}
#define FcGetLangs getLanguages
#define FcStrListCreate getList
namespace prior {
''' + extract(original,'OString mapToFontConfigLangTag(') + '''
}
namespace trial {
''' + extract(candidate,'bool knownLanguage251(').replace('result.reserve(bytes);',
    '::bytes = bytes; result.reserve(bytes);') + extract(candidate,'OString mapToFontConfigLangTag(') + r'''
}
namespace reference {
FcStrSet* inventory;
''' + extract(original,'OString mapToFontConfigLangTag(').replace(
    'std::shared_ptr<FcStrSet> xLangSet(FcGetLangs(), FcStrSetDestroy);',
    'std::shared_ptr<FcStrSet> xLangSet(inventory, [](auto*){});') + '''
}
namespace fixed {
''' + extract(fixed,'bool knownLanguage251(') + extract(fixed,'OString mapToFontConfigLangTag(') + r'''
}
#undef FcGetLangs
#undef FcStrListCreate
int main(){
    for(fail=1;fail<=2;++fail){
        try { trial::knownLanguage251("en"); assert(false); }
        catch(const std::bad_alloc&) {}
    }
    fail=0;
    calls=0;
    auto* set=FcGetLangs();
    auto* list=FcStrListCreate(set);
    std::vector<LanguageTag> probes;
    unsigned size=0, tags=0;
    while(auto* item=FcStrListNext(list)){
        OString s(reinterpret_cast<const char*>(item));
        size+=s.size()+1;
        ++tags;
        assert(trial::knownLanguage251(s.c_str()));
        probes.push_back({s,"missing","unknown",""});
        probes.push_back({"missing",s,"unknown",""});
        probes.push_back({"missing","unknown",s,"XX"});
        auto p=s.find('-');
        if(p!=s.npos) probes.push_back({"missing","unknown",s.substr(0,p),s.substr(p+1)});
    }
    assert(tags && bytes==size && calls==1);
    probes.push_back({"EN-US","EN","en","US"});
    probes.push_back({"zh-Hant-TW","zh-Hant","zh","TW"});
    probes.push_back({"","","",""});
    probes.push_back({"und-x-test","und","unknown","XX"});
    for(auto& s:probes){
        auto n=calls;
        auto expected=prior::mapToFontConfigLangTag(s);
        assert(calls==n+1);
        assert(trial::mapToFontConfigLangTag(s)==expected);
        assert(calls==n+1);
    }
    FcStrListDone(list);
    FcStrSetDestroy(set);
    // Reconstruct FcGetLangs from the SPARC provider, even on hosts
    // whose own Fontconfig vocabulary differs.
    FcStrSet* target = FcStrSetCreate();
    assert(target);
    const char* vocabulary[] = {''' + ','.join('"'+tag+'"' for tag in tags['tags']) + r'''};
    for (const auto* name : vocabulary)
        assert(FcStrSetAdd(target,reinterpret_cast<const FcChar8*>(name)));
    auto verify = [&](const char* name) {
        assert(fixed::knownLanguage251(name) ==
               bool(FcStrSetMember(target,reinterpret_cast<const FcChar8*>(name))));
    };
    for(const auto* name : vocabulary){
        verify(name);
        OString s(name);
        verify((s+"x").c_str());
        verify(s.substr(1).c_str());
    }
    for (char i='a';i<='z';++i)
        for (char j='a';j<='z';++j) {
            char key[4] = {i,j,0,0};
            verify(key);
            for (char k='a';k<='z';++k) {
                key[2]=k;
                verify(key);
            }
        }
    for (auto s : {"","x","AA","FOO","ab-","@a","en-US","zh-XX","zh-cn-x","und-zmth","und-zsye"})
        verify(s);
    auto hostCount = probes.size();
    reference::inventory = target;
    for (const auto* name : vocabulary) {
        OString s(name);
        probes.push_back({s,"missing","unknown",""});
        probes.push_back({"missing",s,"unknown",""});
        probes.push_back({"missing","unknown",s,"XX"});
        auto dash = s.find('-');
        if (dash != s.npos)
            probes.push_back({"missing","unknown",s.substr(0,dash),s.substr(dash+1)});
    }
    auto before = calls;
    for (auto& probe : probes)
        assert(fixed::mapToFontConfigLangTag(probe) == reference::mapToFontConfigLangTag(probe));
    assert(calls==before);
    FcStrSetDestroy(target);
    std::printf("SS2 tags %zu, %zu selections, exhaustive two and three letter membership, no enumeration\n",
                std::size(vocabulary),probes.size());
    FcFini();
    std::printf("%u tags, %u packed bytes, %zu selections matched, one successful enumeration\n",
                tags,bytes,hostCount);
}
'''
with tempfile.TemporaryDirectory() as d:
    exe = Path(d)/'compare'
    flags = shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','fontconfig'],text=True))
    subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-x','c++','-','-o',exe,*flags],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
