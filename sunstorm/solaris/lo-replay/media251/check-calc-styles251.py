"""Exercise the generated style selection and actual filter loader with stand-ins."""
from pathlib import Path
import subprocess
import sys
import tempfile

folder = Path(sys.argv[1])/'sc'
xml = (folder/'res/xml/styles.xml').read_bytes()
doc = (folder/'source/ui/docshell/docsh2.cxx').read_text()
imp = (folder/'source/ui/docshell/impex.cxx').read_text()
table = doc[doc.index('struct Style251'):doc.index('void applyStyle251')]
dispatch = doc[doc.index('void loadCalcStyles251(ScDocument& doc)'):]
loader = imp[imp.index('typedef ScFormatFilterPlugin * (*FilterFn)();'):]
loader = loader[:loader.index('    return *plugin;')+len('    return *plugin;')]+'\n}'
probe = r'''
#include <cassert>
#include <cstring>
#include <fstream>
#include <iterator>
#include <string>
#include <algorithm>
using sal_uInt64 = unsigned long long;
using OUString = std::u16string;
OUString operator""_ustr(const char16_t* p, size_t n) { return {p,n}; }
namespace css::uno { struct DeploymentException { explicit DeploymentException(OUString) {} }; }
namespace rtl::Bootstrap { void expandMacros(OUString&) {} }
#define LIBO_SHARE_FOLDER "share"
#define SVLIBRARY(name) u"libscfiltlo.so"_ustr
constexpr int osl_File_OpenFlag_Read = 1;
std::string contents;
int mode, loads, pins, custom, standard, applied;
struct ScStyleSheetPool { void setAllParaStandard() { ++standard; } };
struct ScDocument {
    ScStyleSheetPool pool;
    ScStyleSheetPool* GetStyleSheetPool() { return &pool; }
};
struct ScFormatFilterPlugin {
    ScFormatFilterPlugin* GetOrcusFilters() { return this; }
    void importODS_Styles(ScDocument&, OUString&) { ++custom; }
};
ScFormatFilterPlugin* create() {
    static ScFormatFilterPlugin obj;
    return mode == 2 ? nullptr : &obj;
}
struct ScFormatFilter { static ScFormatFilterPlugin& Get(); };
void thisModule() {}
namespace osl {
struct FileBase {
    enum { E_None };
    static void getSystemPathFromFileURL(const OUString& url, OUString& path) { path = url; }
};
struct File {
    size_t offset = 0;
    explicit File(const OUString&) {}
    int open(int) { return mode == -1; }
    int read(char* buf, size_t size, sal_uInt64& n) {
        n = std::min({size, contents.size()-offset, size_t(321)});
        std::memcpy(buf, contents.data()+offset, n);
        offset += n;
        return mode == -2;
    }
};
struct Module {
    bool loadRelative(void(*)(), const OUString& name) {
        assert(name == u"libscfiltlo.so");
        ++loads;
        return mode != 0;
    }
    auto getFunctionSymbol(const char* name) {
        assert(!std::strcmp(name,"ScFilterCreate"));
        return mode == 1 ? nullptr : &create;
    }
    void release() { ++pins; }
};
}
''' + loader + table + r'''
void applyStyle251(ScStyleSheetPool&, const Style251& s) {
    if (std::u16string(s.name) == u"Note")
        assert(s.border && s.bg == 0xffffcc && s.fg == 0x333333);
    if (std::u16string(s.name) == u"Result")
        assert(s.bold == 1 && s.italic == 1 && s.underline);
    if (std::u16string(s.name) == u"Heading 1")
        assert(s.height == 360 && std::u16string(s.parent) == u"Heading");
    ++applied;
}
''' + dispatch + r'''
int main(int argc, char** argv) {
    assert(argc == 2);
    std::ifstream in(argv[1], std::ios::binary);
    const std::string original{std::istreambuf_iterator<char>(in),{}};
    contents = original;
    ScDocument doc;
    loadCalcStyles251(doc);
    loadCalcStyles251(doc);
    assert(applied == 36 && standard == 2 && !loads);
    for (mode = -2; mode < 3; ++mode) {
        if (mode >= 0) contents = original + " ";
        try { loadCalcStyles251(doc); assert(false); }
        catch (const css::uno::DeploymentException&) {}
    }
    assert(loads == 3 && !pins && !custom);
    loadCalcStyles251(doc);
    contents = original.substr(0, original.size()-1);
    loadCalcStyles251(doc);
    contents = original;
    contents[original.size()/2] ^= 1;
    loadCalcStyles251(doc);
    contents = original;
    loadCalcStyles251(doc);
    assert(loads == 4 && pins == 1 && custom == 3 && applied == 54 && standard == 6);
}
'''
if not xml or xml.decode() not in table:
    raise ValueError('Expected full styles.xml input')
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'probe'
    subprocess.run(['c++', '-std=c++20', '-x', 'c++', '-', '-o', exe],
                   input=probe, text=True, check=True)
    subprocess.run([exe, folder/'res/xml/styles.xml'], check=True)
print('Bundled styles, short reads, custom selection, errors and reuse passed')
