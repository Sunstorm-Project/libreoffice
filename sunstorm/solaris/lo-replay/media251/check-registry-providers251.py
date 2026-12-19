"""Host check of the generated type dispatch and registry loader with fake modules."""
from pathlib import Path
import subprocess
import sys
import tempfile

manager = Path(sys.argv[1]).read_text()
loader = manager.split('#include <osl/module.hxx>\n', 1)[1].split('namespace unoidl {', 1)[0]
api = Path(__file__).with_name('registry-providers251.cxx').read_text()
api = api[api.index('namespace {'):api.index('#elif defined(SST_SOURCE_IDL)')]
source = r'''
#include <cassert>
#include <string>
#include <cstring>
#define SAL_LOADMODULE_NOW 1
#define SAL_DLLPRIVATE
#define REGISTRY_CALLTYPE
struct OUString: std::u16string {
    using std::u16string::u16string;
    static OUString createFromAscii(const char* s) { return {s, s+strlen(s)}; }
};
OUString operator""_ustr(const char16_t* p, size_t n) { return {p, n}; }
namespace unoidl {
struct Manager {};
struct Provider { int id; };
struct FileFormatException { FileFormatException(const OUString&, const std::u16string&) {} };
}
namespace css::uno { struct DeploymentException { explicit DeploymentException(const OUString&) {} }; }
struct Registry_Api {};
Registry_Api* initRegistry_Api() { static Registry_Api a; return &a; }
using namespace unoidl;
Provider* source(Manager&, const OUString&, bool tree) {
    static Provider file{1}, dir{2};
    return tree ? &dir : &file;
}
Provider* legacy(Manager&, const OUString&, bool tree) {
    assert(!tree);
    static Provider old{3};
    return &old;
}
int attempts, pins, closes, mode;
namespace osl {
struct Module {
    using Func = void(*)();
    std::string file;
    bool loaded = false;
    bool loadRelative(Func, const char* name, int flags) {
        assert(flags == SAL_LOADMODULE_NOW);
        file = name;
        ++attempts;
        return loaded = mode != 0;
    }
    Func getFunctionSymbol(const char* sym) {
        assert(loaded);
        if (mode == 1) return nullptr;
        if (file == "libsstidl.so" && !strcmp(sym,"sst_idl_v1"))
            return reinterpret_cast<Func>(source);
        if (file == "libsstlegacy.so" && !strcmp(sym,"sst_legacy_v1"))
            return reinterpret_cast<Func>(legacy);
        if (file == "libreglo.so" && !strcmp(sym,"initRegistry_Api"))
            return reinterpret_cast<Func>(initRegistry_Api);
        return nullptr;
    }
    void release() { assert(loaded); ++pins; loaded = false; }
    ~Module() { if (loaded) ++closes; }
};
}
''' + loader + api + r'''
int main() {
    Manager m;
    OUString uri;
    assert(attempts == 0);
    for (mode = 0; mode < 2; ++mode) {
        try { openReader251<false>(m,uri,false); assert(false); } catch (FileFormatException&) {}
        try { openReader251<true>(m,uri,false); assert(false); } catch (FileFormatException&) {}
        try { __wrap_initRegistry_Api(); assert(false); } catch (css::uno::DeploymentException&) {}
    }
    assert(attempts == 6 && pins == 0 && closes == 3);
    assert(openReader251<false>(m,uri,false)->id == 1);
    assert(openReader251<false>(m,uri,true)->id == 2);
    assert(attempts == 7 && pins == 1);
    for (int i = 0; i != 3; ++i)
        assert(openReader251<true>(m,uri,false)->id == 3);
    assert(attempts == 8 && pins == 2);
    for (int i = 0; i != 3; ++i)
        assert(__wrap_initRegistry_Api() == initRegistry_Api());
    assert(attempts == 9 && pins == 3 && closes == 3);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'probe'
    subprocess.run(['c++', '-std=c++20', '-x', 'c++', '-', '-o', exe],
                   input=source, text=True, check=True)
    subprocess.run([exe], check=True)
print('Absent modules, missing symbols, retry, isolated first use and reuse passed')
