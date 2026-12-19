"""Exercise the actual dispatch bodies with fake UNO objects and module resolution."""
from pathlib import Path
import subprocess
import tempfile

code = Path(__file__).with_name('draw-providers251.cxx').read_text()
code = code[code.index('class SdrObject;'):]
source = r'''
#include <cassert>
#include <string>
#include <vector>
#define SAL_DLLPUBLIC_EXPORT
#define SAL_DLLPRIVATE
using sal_uInt32 = unsigned;
struct OUString: std::u16string {
    using std::u16string::u16string;
    static OUString createFromAscii(const char* s) { return {s,s+std::char_traits<char>::length(s)}; }
};
OUString operator""_ustr(const char16_t* p, size_t n) { return {p,n}; }
namespace css {
namespace uno {
struct XInterface {};
struct XComponentContext {};
struct Any {};
template<typename T> struct Reference {};
template<typename T> struct Sequence {};
struct DeploymentException { explicit DeploymentException(const std::u16string&) {} };
}
namespace beans { struct PropertyValue {}; }
namespace frame { struct XModel {}; }
namespace task { struct XStatusIndicator {}; }
}
namespace rtl { template<typename T> struct Reference {}; }
struct SdDrawDocument {};
struct SvStream {};
struct SotStorage {};
struct SfxMedium {};
struct SvMemoryStream {};
struct SfxObjectShell {};
struct SdrObject {};
constexpr int SAL_LOADMODULE_NOW = 1;
int mode, loads, pins, closed, writes, shapes;
namespace osl {
struct Module {
    using Fn = void(*)();
    std::string file;
    bool opened = false;
    bool loadRelative(Fn, const char* path, int flag) {
        assert(flag == SAL_LOADMODULE_NOW);
        file = path;
        ++loads;
        return opened = mode != 0;
    }
    Fn getFunctionSymbol(const char*);
    void release() { assert(opened); opened = false; ++pins; }
    ~Module() { if (opened) ++closed; }
};
}
''' + code + r'''
static SvMemoryStream payload;
static css::uno::XInterface service;
bool read(SdDrawDocument&, SvStream&, SotStorage&, SfxMedium&) { return false; }
bool save(SfxObjectShell&, SvMemoryStream*& p) { p = &payload; return true; }
bool write(const std::vector<css::beans::PropertyValue>&, const rtl::Reference<SotStorage>&,
           const css::uno::Reference<css::frame::XModel>&,
           const css::uno::Reference<css::task::XStatusIndicator>&, SvMemoryStream* p, unsigned flags)
{ ++writes; return flags == 37 && p == &payload; }
css::uno::XInterface* create(css::uno::XComponentContext*, const css::uno::Sequence<css::uno::Any>&)
{ return &service; }
void shape(SvStream&, SdrObject* p) { assert(p); ++shapes; }
osl::Module::Fn osl::Module::getFunctionSymbol(const char* symbol)
{
    assert(opened);
    if (mode == 1) return nullptr;
    std::string name = symbol;
    if (file == "libsstpptin.so" && name == "sst_ppt_import_v1")
        return reinterpret_cast<Fn>(&read);
    if (file == "libmsfilterlo.so" && name == "_ZN15SvxMSDffManager11ReadObjTextER8SvStreamP9SdrObject")
        return reinterpret_cast<Fn>(&shape);
    assert(file == "libsstpptout.so");
    if (name == "sst_ppt_export_v1") return reinterpret_cast<Fn>(&write);
    if (name == "sst_ppt_preserve_v1") return reinterpret_cast<Fn>(&save);
    if (name == "sst_pptx_export_v1") return reinterpret_cast<Fn>(&create);
    return nullptr;
}
int main() {
    SdDrawDocument doc;
    SvStream stream;
    SotStorage storage;
    SfxMedium medium;
    SfxObjectShell shell;
    SdrObject object;
    assert(loads == 0);
    for (mode = 0; mode < 2; ++mode) {
        try { ImportPPT(doc,stream,storage,medium); assert(false); }
        catch (const css::uno::DeploymentException&) {}
    }
    assert(loads == 2 && pins == 0 && closed == 1);
    for (int i=0; i<3; ++i) {
        assert(!ImportPPT(doc,stream,storage,medium));
        if (!i) assert(loads == 3 && pins == 1);
        sst_read_shape_v1(stream,&object);
        SvMemoryStream* p = nullptr;
        assert(SaveVBA(shell,p) && p == &payload);
        assert(ExportPPT({}, {}, {}, {}, p, 37));
        assert(css_comp_Impress_oox_PowerPointExport(nullptr,{}) == &service);
    }
    assert(loads == 7 && pins == 5 && writes == 3 && shapes == 3);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'probe'
    subprocess.run(['c++', '-std=c++20', '-x', 'c++', '-', '-o', exe],
                   input=source, text=True, check=True)
    subprocess.run([exe], check=True)
print('Draw dispatch failure, retry, five first calls and repeat calls passed')
