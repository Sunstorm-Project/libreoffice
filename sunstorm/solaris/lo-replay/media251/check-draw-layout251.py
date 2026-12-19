"""Exercise replayed Draw getters and loaders against instrumented host providers."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1])
h = (root/'sd/inc/drawdoc.hxx').read_text()
s = (root/'sd/source/core/drawdoc.cxx').read_text()
fixture = r'''
#include <cassert>
#include <string>
#include <vector>
using OUString = std::string;
template<class T> struct Sequence : std::vector<T> {
    using std::vector<T>::vector;
    int getLength() const { return this->size(); }
};
namespace css::xml::dom { using XNode=int; }
namespace css::uno {
    using XComponentContext=int;
    template<class T> using Reference=T*;
    struct Exception {};
}
using namespace css;
using namespace css::uno;
namespace comphelper {
    bool IsFuzzing(){ return false; }
    int* getProcessComponentContext(){ return nullptr; }
    auto getExpandedUri(int*, OUString name){ return name; }
}
namespace officecfg::Office::Impress::Misc {
    template<int N> struct Config {
        static inline int reads=0;
        static inline Sequence<OUString> files;
        static auto get(){ ++reads; return files; }
    };
    using LayoutListFiles=Config<0>;
    using PresObjListFiles=Config<1>;
}
using namespace officecfg::Office::Impress::Misc;
auto operator""_ustr(const char16_t* p, size_t){ return p; }
struct XNodeList {
    int value;
    int getLength(){return 1;}
    int* item(int){return &value;}
};
struct XDocument {
    XNodeList list;
    XNodeList* getElementsByTagName(const char16_t*){return &list;}
};
int parses=0, builders=0;
struct XDocumentBuilder {
    XDocument* parseURI(OUString name){
        static XDocument a{1}, b{2};
        ++parses;
        if(name=="missing") throw uno::Exception{};
        if(name=="fail") throw 42;
        return name=="override" ? &b : &a;
    }
};
namespace DocumentBuilder {
    auto create(int*){ static XDocumentBuilder b; ++builders; return &b; }
}
#define SAL_DLLPRIVATE
struct SdDrawDocument {
'''
if 'sd::LayoutGeometry251' in h:
    # Keep the provider/override/retry checks for both storage formats.
    # The geometry fixture separately exercises the real extraction code.
    fixture = fixture.replace('#define SAL_DLLPRIVATE', """
namespace sd { struct LayoutGeometry251 { int id; int operator*() const {return id;} }; }
sd::LayoutGeometry251 readGeometry251(int* p, bool){return {*p};}
#define SAL_DLLPRIVATE""")
for name, member in [('Layout','maLayoutInfo'),('Object','maPresObjectInfo')]:
    for pattern in (member+';', 'mb'+name+'Loaded :', 'Init'+name+'Vector() const;'):
        line, = [row for row in h.splitlines() if pattern in row and 'return' not in row]
        fixture += line+'\n'
    start = h.rindex('\n',0,h.index('Get'+name+'Vector() const'))
    fixture += h[start:h.index('\n    }',start)+6]+'\n'
fixture += '};\n'
for name in ('Layout','Object'):
    start = s.index('void SdDrawDocument::Init'+name+'Vector() const')
    fixture += s[start:s.index('\n}',start)+2]+'\n'
fixture += r'''
int main(){
    const SdDrawDocument doc{};
    assert(!builders && !parses);
    LayoutListFiles::files={"default","missing","override"};
    const auto& a=doc.GetLayoutVector();
    assert(a.size()==2 && *a[0]==1 && *a[1]==2);
    assert(&doc.GetLayoutVector()==&a && parses==3 && builders==1);
    assert(LayoutListFiles::reads==1 && !PresObjListFiles::reads);
    PresObjListFiles::files={"default","fail"};
    try { doc.GetObjectVector(); assert(false); } catch(int code){assert(code==42);}
    PresObjListFiles::files={"override"};
    assert(doc.GetObjectVector().size()==1 && *doc.GetObjectVector()[0]==2);
    assert(PresObjListFiles::reads==2 && builders==3 && parses==6);
    const SdDrawDocument empty{};
    LayoutListFiles::files.clear();
    assert(empty.GetLayoutVector().empty() && empty.GetLayoutVector().empty());
    assert(LayoutListFiles::reads==2 && builders==3);
    PresObjListFiles::files={"missing"};
    assert(empty.GetObjectVector().empty() && empty.GetObjectVector().empty());
    assert(PresObjListFiles::reads==3 && builders==4 && parses==7);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'check'
    subprocess.run(['c++','-std=c++20','-x','c++','-','-o',binary],
                   input=fixture, text=True, check=True)
    subprocess.run([binary],check=True)
