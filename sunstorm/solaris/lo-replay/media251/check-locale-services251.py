"""Run the generated locale entry points with a counting module adapter."""
from pathlib import Path
import runpy
import subprocess
import tempfile
import re

here = Path(__file__).resolve().parent
m = runpy.run_path(str(here/'locale-services251.py'))
src = subprocess.check_output(['git','show','HEAD:i18npool/source/registerservices/registerservices.cxx'],
                              cwd=here,text=True)
main, impl = m['sources'](src)
start = main.index('namespace {\nvoid serviceAnchor251')
end = main.index('IMPL_CREATEINSTANCE( ignoreKashida_CTL )',start)
api = main[start:end]
names = re.findall(r'XInterface\* (\w+_get_implementation)\(',api)
assert len(set(names)) == len(names) == 12
cpp = r'''
#include <cassert>
#include <string>
#define SAL_DLLPUBLIC_EXPORT
#define SAL_LOADMODULE_NOW 1
#define SAL_NO_ACQUIRE 0
struct OUString {
    std::string text;
    static OUString createFromAscii(const char* p){return {p};}
};
using namespace std::string_literals;
std::string operator""_ustr(const char16_t*,size_t){return "error";}
std::string operator+(std::string s,OUString t){return s+t.text;}
namespace lang {struct XMultiServiceFactory{};}
namespace uno {
struct Any {};
struct XInterface {};
struct XComponentContext {};
template<class T> struct Sequence { int value=0; };
template<class T> struct Reference {
    T* p;
    Reference(T* ptr=nullptr,int=0):p(ptr){}
};
struct RuntimeException { explicit RuntimeException(std::string){} };
}
namespace css {namespace uno=::uno;}
static int mode=0,loads=0,calls=0,pins=0;
static std::string expected;
static uno::XInterface obj;
static uno::XComponentContext ctx;
static uno::XInterface* make(uno::XComponentContext* c,const uno::Sequence<uno::Any>& a){
    bool diac=expected=="sst_diacritic_v1";
    assert(c==(diac?nullptr:&ctx) && a.value==(diac?0:42));
    ++calls; return &obj;
}
namespace osl {
struct Module {
    bool loadRelative(void(*)(),std::string n,int){
        assert(n=="libsstcalendar.so"); ++loads; return mode>0;
    }
    auto getFunctionSymbol(OUString n){
        assert(n.text==expected); return mode>1?&make:nullptr;
    }
    void release(){++pins;}
};
}
''' + api + '''
int main(){
    assert(!loads);
    expected="sst_''' + names[0] + '''";
    for(mode=0;mode<2;++mode){
        try { '''+names[0]+'''(&ctx,{42}); assert(false); }
        catch(const uno::RuntimeException&) {}
    }
    assert(loads==2 && !pins && !calls);
'''
for name in names:
    cpp += f'''
    expected="sst_{name}";
    for(int i=0;i<2;i++) assert({name}(&ctx,{{42}})==&obj);
'''
cpp += '''
    expected="sst_diacritic_v1";
    for(int i=0;i<2;i++) assert(ignoreDiacritics_CTL_CreateInstance({}).p==&obj);
    assert(loads==15 && pins==13 && calls==26);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'test'
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-x','c++','-','-o',exe],
                   input=cpp,text=True,check=True)
    subprocess.run([exe],check=True)
print('13 locale entry points, missing module and symbol, retry, argument and repeat checks passed')
