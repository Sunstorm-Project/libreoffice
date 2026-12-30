# SPDX-License-Identifier: MPL-2.0
"""Exercise the dynamic locale selector with instrumented module boundaries."""
from pathlib import Path
import re
import runpy
from types import SimpleNamespace
import subprocess
import sys
import tempfile

api = runpy.run_path(str(Path(__file__).with_name('locale-demand251.py')))
src = Path(sys.argv[1])
original = (src/(api['stem']+'.cxx')).read_text()
queries = runpy.run_path(str(Path(__file__).with_name('locale-queries251.py')))
code = queries['getters'](api['adapt'](original))
begin = code.index('{', code.index('lcl_LookupTableHelper::~lcl_LookupTableHelper()'))
teardown = code[begin:code.index('\n}', begin)+2]
rows = api['record'].findall(original)
en = api['Image'](Path(sys.argv[2])/api['english'])
assert len({n for n in en.defs if n.endswith('_en_US')})==19
assert all('getLocaleItem_'+n in en.defs for n,k in rows if k=='EN')
table = code[code.index('constexpr char names251'):code.index('\n#else\n\n#include "localedata_static.hxx"')]
lookup = code[code.index('    unsigned selected251 ='):code.index('\n} // anonymous namespace',code.index('    unsigned selected251 ='))]
# Check the real generator manifests against the SPARC ABI, including
# ti_ET which is built but not listed in the runtime dispatch table.
prior = {name:api['Image'](Path(sys.argv[2])/name) for name in api['stock']}
originals = {}
for name,image in prior.items():
    control = src/'i18npool'/('Library_'+name[3:-3]+'.mk')
    units = re.findall(r'localedata/(localedata_\w+)',control.read_text())
    assert {k.split('_',1)[1] for k in api['getters'](image)}=={u[11:] for u in units}
    originals[name] = [u+'.o' for u in units]
parts = api['partition'](originals)
required = api['expected'](prior)
projected = {}
for name,units in parts.items():
    assert {k.split('_',1)[1] for k in required[name]}=={u[11:-2] for u in units}
    refs = set()
    if name in prior and name!=api['english']:
        refs = prior[name].refs & api['getters'](en)
    projected[name] = SimpleNamespace(soname=name,defs=set(required[name]),refs=refs,
        needed={key for key,defs in required.items() if refs & defs})
api['check_links'](projected,required)


def reject():
    try:
        api['check_links'](projected,required)
    except ValueError:
        return
    raise AssertionError('invalid locale links accepted')


regional = projected[api['english']]
regional.defs.add('getLocaleItem_en_US')
reject()
regional.defs.remove('getLocaleItem_en_US')
projected[api['spanish']].needed.add(api['english'])
reject()
projected[api['spanish']].needed.remove(api['english'])
projected[api['euro']].needed.remove(api['irish'])
reject()
projected[api['euro']].needed.add(api['irish'])
regional.needed.add('libstdc++.so.6')
reject()
regional.needed.remove('libstdc++.so.6')
api['check_links'](projected,required)
print('285 generated objects, 5134 getter owners and original cross-group imports checked')

support = r'''
#include <cassert>
#include <cstdint>
#include <cstring>
#include <memory>
#include <mutex>
#include <optional>
#include <string>
#include <vector>
using sal_Int32 = int32_t;
using sal_uInt16 = uint16_t;
enum class DataLocaleLibrary { EN, ES, EURO, OTHERS };
const char* getLibraryName(DataLocaleLibrary k) {
    return k==DataLocaleLibrary::EN ? "liblocaledata_en.so" :
           k==DataLocaleLibrary::ES ? "es" : k==DataLocaleLibrary::EURO ? "euro" : "others";
}
struct OUString : std::string {
    using std::string::string;
    int getLength() const { return size(); }
    bool equalsAscii(const char* s) const { return *this==s; }
};
struct OString : std::string {
    OString(std::string s):std::string(s){}
    static std::string Concat(const char* p) { return p; }
    const char* getStr() const { return c_str(); }
};
int thisModule;
bool unavailable;
unsigned calls, resident, wrappers;
std::string key;
namespace osl {
struct Module {
    bool loaded = false;
    Module() { ++wrappers; }
    void release() { assert(loaded); loaded=false; }
    ~Module() {
        --wrappers;
        if (loaded) --resident;
    }
    std::string path;
    bool loadRelative(int*,const char* name) {
        ++calls;
        path=name;
        if (unavailable) return false;
        loaded=true;
        ++resident;
        return true;
    }
    const char* getFunctionSymbol(const char* s) {
        key=s;
        return path.c_str();
    }
};
}
struct LocaleDataLookupTableItem {
    DataLocaleLibrary dllName;
    osl::Module* module;
    const char* localeName;
    LocaleDataLookupTableItem(DataLocaleLibrary k,osl::Module* m,const char* n)
        :dllName(k),module(m),localeName(n){}
};
std::mutex maMutex;
std::vector<LocaleDataLookupTableItem> maLookupTable;
using oslGenericFunction = const char*;
''' + (Path(__file__).with_name('locale-symbols251.inc').read_text().replace('public:', '')) + r'''
void clear() {
    for (auto& slot:symbols251) slot={};
    // Static OUString buffers can still be referenced by later destructors.
    assert(wrappers==maLookupTable.size() && resident==wrappers);
    ''' + teardown + r'''
    assert(wrappers==0 && resident==maLookupTable.size());
    resident=0; // simulate process termination before the next case
    maLookupTable.clear();
    calls=0;
}
'''
probe = r'''
const char* request(OUString localeName, OUString aFallback="") {
    const char* pFunction="getLocaleItem";
    bool bFallback=!aFallback.empty();
    std::optional<LocaleDataLookupTableItem> rOutCachedItem;
'''
cases = r'''
int main() {
    for (bool reverse : {false,true}) {
        for (int i=0;i<284;i++) {
            int j=reverse ? 283-i : i;
            auto& row=aLibTable[j];
            const char* name=row.name();
            assert(std::string(name)==expected[j].name && row.library()==expected[j].lib);
            assert(lookup251(name)==unsigned(j+1));
            std::string lib=expected[j].route ? expected[j].route : getLibraryName(row.library());
            assert(request(name)==lib && key==std::string("getLocaleItem_")+name);
            assert(request(name)==lib);
            for (int k=0;k<284;k++) {
                assert(request(name,expected[k].name));
                assert(key==std::string("getLocaleItem_")+expected[j<k?j:k].name);
            }
        }
        assert(calls==8);
        clear();
    }
    assert(std::string(request("en_CA"))=="liblocaledata_en.so" && calls==1);
    assert(std::string(request("en_US"))=="libsstlocaleus.so" && calls==2);
    assert(std::string(request("en_GB"))=="libsstlocalegb.so" && calls==3);
    clear();
    assert(std::string(request("en_AU"))=="libsstlocaleregion.so");
    assert(std::string(request("en_ZA"))=="libsstlocaleregion.so" && calls==1);
    assert(std::string(request("en_IE"))=="libsstlocaleie.so" && calls==2);
    clear();
    assert(!request("en_XY") && !request(OUString("en_US\0X",7)) && calls==0);
    unavailable=true;
    assert(!request("en_US") && calls==1 && maLookupTable.empty());
    unavailable=false;
    assert(request("en_US") && request("en_US") && calls==2);
    assert(request("en_CA") && request("en_GB") && calls==4);
    clear();
}
'''
expect = 'const struct { const char* name; DataLocaleLibrary lib; const char* route; } expected[] = {\n'
for name,group in rows:
    route = 'nullptr'
    if group=='EN':
        route = '"'+api['owner'](api['english'],name)+'"'
    expect += f'{{"{name}",DataLocaleLibrary::{group},{route}}},\n'
expect += '};\n'
with tempfile.TemporaryDirectory() as tmp:
    file = Path(tmp)/'check.cxx'
    file.write_text(support+table+probe+lookup+expect+cases)
    subprocess.run(['c++','-std=c++17','-O1','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    file,'-o',file.with_suffix('')],check=True)
    subprocess.run([file.with_suffix('')],check=True)
print('284 locales, all alias pairs in both module orders, missing provider and retry passed')
