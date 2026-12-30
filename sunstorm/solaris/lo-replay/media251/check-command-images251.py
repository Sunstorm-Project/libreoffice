# SPDX-License-Identifier: MPL-2.0
"""Compare both resolvers against packaged command flags with counted repository images."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

here = Path(__file__).resolve().parent
ops = runpy.run_path(str(here/'command-images251.py'))
src, registry = map(Path, sys.argv[1:])
folder = src/ops['folder']
name = '{http://openoffice.org/2001/registry}name'


def commands(path):
    for group in ET.parse(path).findall('node/node'):
        if group.get(name) in ('Commands','Popups'):
            for cmd in sorted(group.findall('node'), key=lambda item: (len(item.get(name)), item.get(name))):
                for prop in cmd.findall('prop'):
                    if prop.get(name) == 'Properties' and int(prop.findtext('value')) & 1:
                        yield cmd.get(name)


def part(text, start, end):
    a = text.index(start)
    return text[a:text.index(end, a)]


def body(text):
    return '\n'.join(line for line in text.splitlines() if not line.startswith(('#include', '#pragma')))


def catalog():
    source = (src/'framework/source/uielement/uicommanddescription.cxx').read_text()
    impl = ops['provider'](index['patch'](source))
    return (part(impl, 'static SstCommandCatalog stockCommands251(', 'SstCommandCatalog ConfigurationAccess_UICommand::defaults251()')
            + part(impl, 'SstCommandCatalog imageCatalog251(XNameAccess*', 'void ConfigurationAccess_UICommand::ensureLoaded251()'))


def render(control):
    header = (folder/'CommandImageResolver.hxx').read_text()
    resolver = (src/ops['resolver']).read_text()
    service = (src/(ops['manager']+'.cxx')).read_text()
    if not control:
        features = runpy.run_path(str(here/'feature-constructors251.py'))
        resolver = ops['images'](features['specialize'](str(ops['resolver']), resolver))
        service = ops['service'](service)
        header = ops['header'](header)
        # Inspect retained strings without changing the implementation.
        header = header.replace('private:', 'public:')
    image = (folder/'ImageList.cxx').read_text()
    return '\n'.join([
        prelude, body((folder/'ImageList.hxx').read_text()),
        part(image, 'ImageList::ImageList(const', '// FIXME:'),
        part(image, 'void ImageList::AddImage(', 'void ImageList::ReplaceImage('),
        part(image, 'Image ImageList::GetImage(', 'sal_uInt16 ImageList::GetImagePos('),
        part(image, 'void ImageList::ImplAddImage(', 'void ImageList::ImplRemoveImage('),
        body(header), body(resolver),
        provider, catalog(), part(service, 'void CmdImageList::initialize()', 'Image CmdImageList::getImageFrom'),
        part(service, 'std::vector<OUString>& CmdImageList::getImageCommandNames()', 'GlobalImageList::Global'),
        tests])


prelude = r"""
#include "command-index251.hxx"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <fstream>
#include <map>
#include <memory>
#include <tuple>
#include <unordered_map>
#include <vector>
#include <rtl/ustrbuf.hxx>
#include <com/sun/star/uno/Sequence.hxx>
#include <tools/urlobj.hxx>
#define SAL_WARN_IF(...)
#define SAL_INFO(...)
class Bitmap;
static int created;
struct Image {
    OUString url;
    Image() = default;
    explicit Image(const OUString& name): url(name) { ++created; }
    bool operator!() const { return url.isEmpty(); }
};
namespace vcl {
enum class ImageType {Size16, Size26, Size32};
enum class ImageWritingDirection {DontCare, RightLeftTopBottom};
}
struct Application {
    inline static OUString theme;
    static Application GetSettings() { return {}; }
    Application GetStyleSettings() const { return {}; }
    OUString DetermineIconTheme() const { return theme; }
};
"""
provider = r"""
using css::uno::Sequence;
static const auto UICOMMANDDESCRIPTION_NAMEACCESS_COMMANDIMAGELIST = u"ImageList"_ustr;
struct NoSuchElementException {};
struct WrappedTargetException {};
struct XNameAccess {
    virtual ~XNameAccess() = default;
    int lists = 0;
    bool missing = false;
    Sequence<OUString> names;
    XNameAccess& getByName(const OUString& key) {
        if (missing) throw NoSuchElementException();
        if (key == u"ImageList") ++lists;
        return *this;
    }
    template<typename T> void operator>>=(T&) {}
    void operator>>=(Sequence<OUString>& result) { result = names; }
};
namespace uno {
template<typename T> struct Reference {
    T* p;
    Reference(T* x):p(x){}
    T* get() const { return p; }
    T* operator->() { return p; }
    bool is() const { return p; }
};
}
namespace frame {
struct theUICommandDescription {
    static XNameAccess* get(XNameAccess* p) { return p; }
};
}
struct SvtSysLocale {
    static inline OUString language = u"en-US"_ustr;
    SvtSysLocale GetUILanguageTag() const { return {}; }
    OUString getBcp47() const { return language; }
};
constexpr unsigned COMMAND_PROPERTY_IMAGE = 1;
struct UICommandDescription : XNameAccess {};
struct ConfigurationAccess_UICommand : XNameAccess {
    SstCommandCatalog table;
    SstCommandCatalog imageCatalog251() { return table; }
};
struct CmdImageList {
    bool m_bInitialized = false;
    XNameAccess* m_xContext;
    OUString m_aModuleIdentifier;
    vcl::CommandImageResolver m_aResolver;
    void initialize();
    std::vector<OUString>& getImageCommandNames();
};
"""
tests = r"""
int main(int argc, char** argv) {
    assert(argc == 3);
    std::ifstream input(argv[1]);
    std::vector<OUString> names;
    for (std::string s; std::getline(input, s);) names.push_back(OUString::fromUtf8(s));
    assert(!names.empty());
    XNameAccess source;
    source.names = Sequence<OUString>(names.data(), names.size());
    CmdImageList module{false, &source, u"Module"_ustr, {}};
    source.missing = true;
    module.initialize();
    assert(!module.m_bInitialized && created == 0);
    source.missing = false;
    if (CONTROL) module.initialize();
    assert(module.getImageCommandNames() == names);
    module.initialize();
    assert(source.lists == (CONTROL ? 2 : 1) && created == 0);
    auto* chosen = &module;
#if !CONTROL
    const OUString which = OUString::fromUtf8(argv[2]);
    const bool generic = which == u"Generic";
    UICommandDescription global;
    ConfigurationAccess_UICommand local;
    CmdImageList stock{false, generic ? static_cast<XNameAccess*>(&global)
                                     : static_cast<XNameAccess*>(&local),
                       generic ? OUString() : u"Module"_ustr, {}};
    if (which != u"synthetic") {
        unsetenv("SST251_COMMANDS");
        assert(!imageCatalog251(&global,true).entries);
        setenv("SST251_COMMANDS","1",1);
        SvtSysLocale::language = u"fr-FR"_ustr;
        assert(!imageCatalog251(&global,true).entries);
        SvtSysLocale::language = u"en-US"_ustr;
        OUString file = u"."_ustr + which + u"Commands/UserInterface/Commands"_ustr;
        local.table = stockCommands251(file);
        assert(local.table.entries);
        for (unsigned i=0; i<local.table.count; ++i) {
            auto& entry = local.table.entries[i];
            auto key = OUString::fromUtf8(local.table.keys+entry.key);
            bool present = std::find(names.begin(), names.end(), key) != names.end();
            assert(present == bool(entry.properties & 1));
        }
        assert(!imageCatalog251(&source, true).entries && !imageCatalog251(&source, false).entries);
        stock.initialize();
        assert(stock.m_bInitialized && global.lists == 0 && local.lists == 0);
        chosen = &stock;
    }
#endif
    auto& resolver = chosen->m_aResolver;
    using T = vcl::ImageType;
    using D = vcl::ImageWritingDirection;
    assert(!resolver.hasImage(u".uno:NotRegistered251"_ustr));
    assert(!resolver.getImageFromCommandURL(T::Size16,D::DontCare,u".uno:NotRegistered251"_ustr));
    for (auto& n : names) assert(resolver.hasImage(n));
    assert(created == 0);
    auto first = resolver.getImageFromCommandURL(T::Size16,D::DontCare,names.front());
    assert(!!first && created == (CONTROL ? int(names.size()) : 1));
    auto count = created;
    assert(resolver.getImageFromCommandURL(T::Size16,D::DontCare,names.front()).url == first.url);
    assert(created == count);
    std::fprintf(stderr, "%zu registrations, %d list reads, %d images on first request\n",
                 names.size(),chosen->m_xContext->lists,created);
#if !CONTROL
    if (chosen != &module) {
        assert(resolver.m_aImageNameVector.empty() && resolver.m_aImageCommandNameVector.empty());
        assert(resolver.m_aCommandToImageNameMap.size() == 1);
        assert(chosen->getImageCommandNames() == names && chosen->getImageCommandNames() == names);
        assert(chosen->m_xContext->lists == 0 && created == 1);
    }
#endif
    for (auto size : {T::Size16,T::Size26,T::Size32})
        for (auto dir : {D::DontCare,D::RightLeftTopBottom})
            for (auto& n : names) {
                auto img = resolver.getImageFromCommandURL(size, dir, n);
                assert(!!img);
                std::puts(OUStringToOString(img.url, RTL_TEXTENCODING_UTF8).getStr());
            }
    count = created;
    Application::theme = u"changed"_ustr;
    assert(resolver.getImageFromCommandURL(T::Size16,D::DontCare,names.front()).url == first.url);
    assert(created == count + (CONTROL ? int(names.size()) : 1));
    if (!CONTROL) {
        resolver.registerCommands({u".uno:Mixed"_ustr,u".uno:MIXED"_ustr});
        assert(!resolver.hasImage(names.front()));
        count = created;
        for (const auto& cmd : resolver.getCommandNames())
            assert(resolver.getImageFromCommandURL(T::Size16,D::DontCare,cmd).url
                   == u"private:graphicrepository/cmd/sc_mixed.png");
        assert(created == count + 1);
    }
}
"""

build = Path('/tmp/check')
lib = build/'instdir_for_build/program'
work = build/'workdir_for_build'
flags = ['c++','-std=c++20','-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all',
         '-no-pie','-DOSL_DEBUG_LEVEL=0','-DUNX','-DLINUX','-DCPPU_ENV=gcc3','-DLIBO_INTERNAL_ONLY',
         '-I'+str(src/'include'),'-I'+str(build/'config_build'),
         '-I'+str(work/'UnoApiHeadersTarget/udkapi/normal'),
         '-I'+str(work/'UnoApiHeadersTarget/offapi/normal'),
         '-I'+str(work/'UnpackedTarball/boost')]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    index = runpy.run_path(str(here/'command-index251.py'))
    table = subprocess.check_output([sys.executable, '-IB', here/'command-table251.py', registry])
    assert ops['sha256'](table).hexdigest() == ops['table_hash']
    (root/'command-index251.inc').write_text(index['catalog'](table.decode()))
    flags += ['-I'+str(here), '-I'+str(root)]
    for control in (True,False):
        exe = root/str(control)
        subprocess.run([*flags,'-DCONTROL='+str(int(control)),'-x','c++','-','-o',exe,
                        '-L'+str(lib),'-l:libtllo.so','-l:libuno_cppu.so.3','-l:libuno_sal.so.3'],
                       input=render(control),text=True,check=True)
    for module in ('Generic','Writer','Calc','DrawImpress','synthetic'):
        if module == 'synthetic':
            names = ['.uno:Foo?Value:string=a/b','.uno:Foo?Value:string=a/b',
                     'https://example.invalid/path/file','file:///tmp/abc','.uno:']
        else:
            names = list(commands(registry/(module+'Commands.lazy')))
            assert names
        path = root/module
        path.write_text('\n'.join(names)+'\n')
        prior, current = (subprocess.check_output([root/mode,path,module]) for mode in ('True','False'))
        assert prior == current and len(prior.splitlines()) == 6*len(names)
        print(module,len(names),'commands matched for all sizes and directions')
