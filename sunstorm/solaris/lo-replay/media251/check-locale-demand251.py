# SPDX-License-Identifier: MPL-2.0
"""Exercise the dynamic locale selector with instrumented module boundaries."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

api = runpy.run_path(str(Path(__file__).with_name('locale-demand251.py')))
src = Path(sys.argv[1])
original = (src/(api['stem']+'.cxx')).read_text()
code = api['adapt'](original)
rows = api['record'].findall(original)
en = api['Image'](Path(sys.argv[2])/api['english'])
assert len({n for n in en.defs if n.endswith('_en_US')})==19
assert all('getLocaleItem_'+n in en.defs for n,k in rows if k=='EN')
table = code[code.index('constexpr char names251'):code.index('\n#else\n\n#include "localedata_static.hxx"')]
lookup = code[code.index('    unsigned selected251 ='):code.index('\n} // anonymous namespace',code.index('    unsigned selected251 ='))]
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
unsigned calls;
std::string key;
namespace osl {
struct Module {
    std::string path;
    bool loadRelative(int*,const char* name) {
        ++calls;
        path=name;
        return !unavailable;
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
void clear() {
    for (auto& row:maLookupTable) delete row.module;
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
            std::string lib=j ? getLibraryName(row.library()) : "libsstlocaleus.so";
            assert(request(name)==lib && key==std::string("getLocaleItem_")+name);
            assert(request(name)==lib);
            for (int k=0;k<284;k++) {
                assert(request(name,expected[k].name));
                assert(key==std::string("getLocaleItem_")+expected[j<k?j:k].name);
            }
        }
        assert(calls==5);
        clear();
    }
    assert(std::string(request("en_CA"))=="liblocaledata_en.so" && calls==1);
    assert(std::string(request("en_US"))=="libsstlocaleus.so" && calls==2);
    assert(std::string(request("en_GB"))=="liblocaledata_en.so" && calls==2);
    clear();
    assert(!request("en_XY") && !request(OUString("en_US\0X",7)) && calls==0);
    unavailable=true;
    assert(!request("en_US") && calls==1 && maLookupTable.empty());
    unavailable=false;
    assert(request("en_US") && request("en_US") && calls==2);
    assert(request("en_CA") && request("en_GB") && calls==3);
    clear();
}
'''
expect = 'const struct { const char* name; DataLocaleLibrary lib; } expected[] = {\n'
expect += ''.join(f'{{"{n}", DataLocaleLibrary::{k}}},\n' for n,k in rows)+'};\n'
with tempfile.TemporaryDirectory() as tmp:
    file = Path(tmp)/'check.cxx'
    file.write_text(support+table+probe+lookup+expect+cases)
    subprocess.run(['c++','-std=c++17','-O1','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    file,'-o',file.with_suffix('')],check=True)
    subprocess.run([file.with_suffix('')],check=True)
print('284 locales, all alias pairs in both module orders, missing provider and retry passed')
