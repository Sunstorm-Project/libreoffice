"""Exercise generated operation boundaries with a counting host module loader."""
from pathlib import Path
import runpy
import subprocess
import tempfile

src = runpy.run_path(str(Path(__file__).resolve().parents[1]/'operation-providers.py'))
stub = r'''
#include <cassert>
#include <memory>
#include <string>
#define SAL_DLLPUBLIC_EXPORT
#define SAL_LOADMODULE_NOW 1
#define SAL_WARN(...)
using sal_Int16 = short;
using sal_uInt32 = unsigned;
constexpr int RET_OK = 1;
constexpr auto operator""_ustr(const char16_t* s, size_t) { return s; }
namespace css {
namespace uno {
template<class T> using Reference = T*;
struct RuntimeException { const char16_t* reason; };
}
namespace awt { struct XWindow {} window; }
namespace task { struct XStatusIndicator {} progress; }
namespace frame { struct XModel {} doc; }
}
namespace rtl { template<class T> using Reference = std::unique_ptr<T>; }
int loads, mode, result, live, imports;
namespace textconversiondlgs {
struct ChineseTranslation_UnoDialog {
    explicit ChineseTranslation_UnoDialog(css::awt::XWindow* w) {
        assert(w == &css::awt::window);
        ++live;
    }
    ~ChineseTranslation_UnoDialog() { --live; }
    short execute() { return result; }
    bool getIsDirectionToSimplified() { assert(result); return true; }
    bool getIsTranslateCommonTerms() { assert(result); return false; }
};
}
struct SvStream {} stream;
using sal_uInt8 = unsigned char;
struct SotStorage {} storage;
namespace svt { struct EmbeddedObjectRef {} obj; }
int written;
struct SvxMSExportOLEObjects {
    explicit SvxMSExportOLEObjects(unsigned flags) { assert(flags == 0); }
    void ExportOLEObject(const svt::EmbeddedObjectRef& o, SotStorage& s) {
        assert(&o == &svt::obj && &s == &storage);
        ++written;
    }
};
namespace msfilter::rtfutil {
bool ExtractOLE2FromObjdata(int n) { return n == 9; }
bool StripMetafileHeader(int& n) { --n; return true; }
void WriteHex(const sal_uInt8* p, unsigned n, SvStream* s, unsigned limit = 64) {
    assert(*p == 7 && n == 1 && s == &stream && limit == 64);
    ++written;
}
}
struct SvxMSDffManager {
    static int GetFilterNameFromClassID(int n) { return n+1; }
    static void ExtractOwnStream(int& n) { ++n; }
};
unsigned ImportCGM(SvStream& s, css::frame::XModel* const& m,
                   css::task::XStatusIndicator* const& t) {
    assert(&s == &stream && m == &css::frame::doc && t == &css::task::progress);
    ++imports;
    return 42;
}
'''
module = r'''
namespace osl {
struct Module {
    std::string file;
    bool loadRelative(void(*)(), const char* name, int flags) {
        assert(flags == 1);
        file = name;
        ++loads;
        return mode != 0;
    }
    using Func = void(*)();
    Func getFunctionSymbol(std::string key) {
        if (mode == 1) return nullptr;
        if (file == "libicglo.so" && key == "sunstorm_cgm_v1")
            return reinterpret_cast<Func>(sunstorm_cgm_v1);
        if (file == "libtextconversiondlgslo.so" && key == "sunstorm_chinese_v1")
            return reinterpret_cast<Func>(sunstorm_chinese_v1);
        if (file == "libmsfilterlo.so" && key == "sunstorm_reqif_v1")
            return reinterpret_cast<Func>(sunstorm_reqif_v1);
        return nullptr;
    }
};
}
'''
test = r'''
int main() {
    bool a = false, b = true;
    auto translate = [&] { return translate251(&css::awt::window, a, b); };
    auto draw = [&] { return importCGM251(stream, &css::frame::doc, &css::task::progress); };
    assert(!loads);
    for (mode = 0; mode < 2; ++mode) {
        try { translate(); assert(false); } catch (const css::uno::RuntimeException&) {}
        assert(!draw() && !imports && !live);
    }
    assert(loads == 4);
    assert(!translate() && !a && b && !live && loads == 5);
    result = RET_OK;
    assert(translate() == RET_OK && a && !b && !live && loads == 5);
    assert(draw() == 42 && draw() == 42 && imports == 2 && loads == 6);
    for (mode = 0; mode < 2; ++mode) {
        try { reqif251(); assert(false); } catch (const css::uno::RuntimeException&) {}
    }
    int n = 1;
    const sal_uInt8 byte = 7;
    assert(reqif251().extract(9) && reqif251().strip(n) && !n);
    reqif251().stream(n);
    assert(n == 1 && reqif251().filterName(n) == 2);
    reqif251().hex(&byte, 1, &stream);
    reqif251().write(svt::obj, storage);
    assert(written == 2 && loads == 9);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for header in ('osl/module.hxx', 'sal/log.hxx', 'filter/msfilter/msdffimp.hxx',
                   'filter/msfilter/msoleexp.hxx', 'filter/msfilter/rtfutil.hxx'):
        (root/header).parent.mkdir(parents=True, exist_ok=True)
        (root/header).touch()
    source = root/'test.cxx'
    source.write_text(stub + src['dialog_api'] + src['cgm_api']
                      + src['ole_table'] + src['ole_api'] + module
                      + src['loader'] + src['dialog_call'] + 'namespace {\n'
                      + src['cgm_call'] + 'namespace {\n' + src['ole_call'] + test)
    subprocess.run(['c++', '-std=c++20', '-I', root, source, '-o', root/'test'], check=True)
    subprocess.run([root/'test'], check=True)
    print('Host provider load, retry, cancellation and repeat checks passed')
