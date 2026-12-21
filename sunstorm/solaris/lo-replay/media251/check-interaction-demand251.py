"""Run generated UUI dispatch with counted host doubles and compare service inventories."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

m = runpy.run_path(str(Path(__file__).with_name('interaction-demand251.py')))
source, old, new = map(Path, sys.argv[1:])
before, after = [p.read_text() for p in (old, new)]
assert m['registry'](before) == after
def inventory(data):
    return [(c.get('uri'), i.get('name'), i.get('constructor'), tuple(s.get('name') for s in i))
            for c in ET.fromstring(data) for i in c]
changes = [(a,b) for a,b in zip(inventory(before), inventory(after), strict=True) if a != b]
(a,b), = changes
assert a[0].endswith('/libuuilo.so') and a[2] == m['original']
assert b[0].endswith('/libsstinteraction.so') and b[2] == m['entry']
assert a[1] == b[1] and a[3] == b[3] and len(a[3]) == 3
for bad in [after, before.replace(m['original'],'changed'), before.replace('libuuilo.so','missing')]:
    try:
        m['registry'](bad)
    except ValueError:
        continue
    raise AssertionError('unexpected registration accepted')

code = m['transform'](source.read_text())
dispatch = code[code.index('using Construct ='):code.index('\n}\n\nextern "C"')]
fixture = r'''
#include <cassert>
#include <mutex>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std::string_literals;
std::string operator""_ustr(const char16_t* p, size_t n) { return std::string(p,p+n); }
#define SAL_CALL
using sal_Bool = bool;
constexpr int SAL_LOADMODULE_LAZY=1, SAL_LOADMODULE_GLOBAL=2, SAL_NO_ACQUIRE=3;
namespace uno {
using RuntimeException = std::runtime_error;
using XComponentContext = int;
using Any = int;
template<class T> using Sequence = std::vector<T>;
constexpr int UNO_QUERY_THROW=4;
struct XInterface {
    int parent=0, message=0, calls=0;
    void initialize(Sequence<Any> args) {
        if (args.at(0)<0) throw RuntimeException("initialization failed");
        parent=args.at(0);
        message=args.at(1);
    }
    void handle(int x) { calls+=x; }
    bool handleInteractionRequest(int x) { handle(x); return x>0; }
};
template<class T> struct Reference {
    T* ptr;
    Reference(T* p=nullptr,int=0):ptr(p){}
    Reference(const Reference& r,int):ptr(r.ptr){}
    operator int() const {return *ptr;}
    T* get() const {return ptr;}
    bool is() const {return ptr;}
    T* operator->() const {return ptr;}
    void set(Reference ref,int) {ptr=ref.ptr;}
};
}
namespace task { using XInteractionHandler2=uno::XInterface; using XInteractionRequest=int; }
namespace lang { using XInitialization=uno::XInterface; }
int mode=0, opens=0, closes=0, creates=0;
uno::XInterface impl[4];
uno::XInterface* create(int* ctx,const std::vector<int>& args) {
    assert(*ctx==9 && args.empty());
    return &impl[creates++];
}
namespace osl {
struct Module {
    bool held=false;
    bool loadRelative(void(*)(),std::string path,int flags) {
        assert(path=="libuuilo.so" && flags==3);
        ++opens;
        return held=mode!=0;
    }
    auto getFunctionSymbol(std::string name) {
        assert(name=="com_sun_star_comp_uui_UUIInteractionHandler_get_implementation");
        return mode==1 ? nullptr : create;
    }
    void release(){held=false;}
    ~Module(){if(held)++closes;}
};
}
struct UUIInteractionHandler {
    int context=9;
    uno::Reference<int> m_context{&context};
    int m_parent=3,m_message=5;
    uno::Reference<task::XInteractionHandler2> m_handler;
    std::mutex m_mutex;
    uno::Reference<task::XInteractionHandler2> provider();
    void handle(const uno::Reference<int>&);
    bool handleInteractionRequest(const uno::Reference<int>&);
};
''' + dispatch + r'''
int main(){
    UUIInteractionHandler a,b;
    int one=1, three=3, four=4, zero=0;
    assert(!opens && !creates);
    a.m_parent=-1;
    for(mode=0;mode<3;++mode){
        try { a.handle(&one); assert(false); } catch(const uno::RuntimeException&) {}
        assert(!a.m_handler.is());
    }
    assert(opens==3 && closes==1 && creates==1);
    a.m_parent=7;
    a.handle(&three);
    assert(a.handleInteractionRequest(&four) && !a.handleInteractionRequest(&zero));
    assert(creates==2 && impl[1].calls==7 && impl[1].parent==7 && impl[1].message==5);
    b.handle(&one);
    assert(opens==3 && creates==3 && impl[2].calls==1 && impl[2].parent==3);
}
'''
with tempfile.TemporaryDirectory() as d:
    exe = Path(d)/'interaction'
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-x','c++','-','-o',exe],
                   input=fixture,text=True,check=True)
    subprocess.run([exe],check=True)
print('Single registration change, three negative controls and generated handler dispatch passed')
