"""Defer optional Writer, Calc and Draw operations until first use."""
from pathlib import Path
import re
import sys

dialogs = ('sw/source/uibase/uiview/viewling.cxx', 'sw/source/uibase/shells/annotsh.cxx',
           'sw/source/uibase/shells/drwtxtsh.cxx', 'sc/source/ui/view/cellsh1.cxx',
           'sd/source/ui/func/fuhhconv.cxx')
cgm = 'sd/source/filter/cgm/sdcgmfilter.cxx'
translation = 'svx/source/unodialogs/textconversiondlgs/chinese_translation_unodialog.cxx'
importer = 'filter/source/graphicfilter/icgm/cgm.cxx'

# The providers use UNO and can leave references to their static data in
# the caller. Keep a successful load alive for the client module lifetime.
loader = '''
#include <osl/module.hxx>
#include <sal/log.hxx>
namespace {
void providerAnchor251() {}
struct MissingProvider251 {};
template<typename Fn> struct Operation251 {
    osl::Module module;
    Fn call;
    Operation251(const char* file, const char* entry) {
        if (!module.loadRelative(providerAnchor251, file, SAL_LOADMODULE_NOW)
            || !(call = reinterpret_cast<Fn>(module.getFunctionSymbol(entry)))) {
            SAL_WARN("desktop", "Missing operation provider " << file << " (" << entry << ")");
            throw MissingProvider251{};
        }
    }
};
'''

dialog_api = '''
extern "C" SAL_DLLPUBLIC_EXPORT sal_Int16 sunstorm_chinese_v1(
    const css::uno::Reference<css::awt::XWindow>& parent, bool* simplified, bool* common)
{
    rtl::Reference<textconversiondlgs::ChineseTranslation_UnoDialog> dialog(
        new textconversiondlgs::ChineseTranslation_UnoDialog(parent));
    const auto result = dialog->execute();
    if (result == RET_OK) {
        *simplified = dialog->getIsDirectionToSimplified();
        *common = dialog->getIsTranslateCommonTerms();
    }
    return result;
}
'''

dialog_call = '''
sal_Int16 translate251(const css::uno::Reference<css::awt::XWindow>& parent,
                       bool& simplified, bool& common) {
    using Fn = sal_Int16 (*)(const css::uno::Reference<css::awt::XWindow>&, bool*, bool*);
    try {
        static Operation251<Fn> provider("libtextconversiondlgslo.so", "sunstorm_chinese_v1");
        return provider.call(parent, &simplified, &common);
    } catch (const MissingProvider251&) {
        throw css::uno::RuntimeException(u"Chinese translation dialog unavailable"_ustr);
    }
}
}
'''

cgm_api = '''
extern "C" SAL_DLLPUBLIC_EXPORT sal_uInt32 sunstorm_cgm_v1(
    SvStream& input, const css::uno::Reference<css::frame::XModel>& model,
    const css::uno::Reference<css::task::XStatusIndicator>& status)
{
    return ImportCGM(input, model, status);
}
'''
cgm_call = '''
sal_uInt32 importCGM251(SvStream& input, const css::uno::Reference<css::frame::XModel>& model,
                        const css::uno::Reference<css::task::XStatusIndicator>& status) {
    try {
        static Operation251<decltype(&ImportCGM)> provider("libicglo.so", "sunstorm_cgm_v1");
        return provider.call(input, model, status);
    } catch (const MissingProvider251&) {
        return 0; // ImportCGM failure
    }
}
}
'''


html_reader = 'sw/source/filter/html/htmlreqifreader.cxx'
html_plugin = 'sw/source/filter/html/htmlplug.cxx'
rtf_provider = 'filter/source/msfilter/rtfutil.cxx'

# Both sides are built together. Derive the signatures from upstream headers
# and keep the overloaded OLE call inside the provider.
ole_table = """
#include <filter/msfilter/msdffimp.hxx>
#include <filter/msfilter/msoleexp.hxx>
#include <filter/msfilter/rtfutil.hxx>
struct OleOps251 {
    decltype(&msfilter::rtfutil::ExtractOLE2FromObjdata) extract;
    decltype(&msfilter::rtfutil::StripMetafileHeader) strip;
    void (*hex)(const sal_uInt8*, sal_uInt32, SvStream*);
    decltype(&SvxMSDffManager::GetFilterNameFromClassID) filterName;
    decltype(&SvxMSDffManager::ExtractOwnStream) stream;
    void (*write)(const svt::EmbeddedObjectRef&, SotStorage&);
};
"""
ole_api = """
extern "C" SAL_DLLPUBLIC_EXPORT const OleOps251* sunstorm_reqif_v1()
{
    static const OleOps251 ops {
        msfilter::rtfutil::ExtractOLE2FromObjdata,
        msfilter::rtfutil::StripMetafileHeader,
        [](const sal_uInt8* bytes, sal_uInt32 size, SvStream* stream) {
            msfilter::rtfutil::WriteHex(bytes, size, stream);
        },
        SvxMSDffManager::GetFilterNameFromClassID,
        SvxMSDffManager::ExtractOwnStream,
        [](const svt::EmbeddedObjectRef& obj, SotStorage& storage) {
            SvxMSExportOLEObjects(0).ExportOLEObject(obj, storage);
        }
    };
    return &ops;
}
"""
ole_call = """
const OleOps251& reqif251() {
    try {
        static Operation251<const OleOps251* (*)()> provider("libmsfilterlo.so", "sunstorm_reqif_v1");
        return *provider.call();
    } catch (const MissingProvider251&) {
        throw css::uno::RuntimeException(u"ReqIF embedded object filter unavailable"_ustr);
    }
}
}
"""


def once(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(old)
    return text.replace(old, new)


def adapt(root):
    changes = {}
    for name in dialogs:
        p = root/name
        s = p.read_text()
        inc = '#include <svx/chinese_translation_unodialog.hxx>'
        s = once(s, inc, inc+'\n#include <com/sun/star/uno/RuntimeException.hpp>\n'+loader+dialog_call)
        parent = 'xParentWindow' if name == dialogs[0] else '{}'
        match = re.search(r'(?m)^( +)rtl::Reference< *textconversiondlgs::ChineseTranslation_UnoDialog *> xDialog\(new textconversiondlgs::ChineseTranslation_UnoDialog\(' + re.escape(parent) + r'\)\);', s)
        if not match:
            raise ValueError(name)
        s = once(s, match[0], match[1]+'bool bToSimplified = false, bCommonTerms = false;')
        s = once(s, 'xDialog->execute()', 'translate251('+parent+', bToSimplified, bCommonTerms)')
        for key in ('bool bToSimplified = xDialog->getIsDirectionToSimplified();',
                    'bool bCommonTerms = xDialog->getIsTranslateCommonTerms();'):
            s = once(s, key, '')
        changes[p] = re.sub(r'\n +//get some parameters from the dialog\n +\n +\n', '\n', s)
    p = root/cgm
    inc = '#include <filter/importcgm.hxx>'
    changes[p] = once(once(p.read_text(), 'ImportCGM(', 'importCGM251(', 3)
                      .replace('TestimportCGM251(', 'TestImportCGM('), inc, inc+'\n'+loader+cgm_call)
    for file, text in ((translation, '\n#include <rtl/ref.hxx>\n'+dialog_api), (importer, cgm_api)):
        p = root/file
        changes[p] = p.read_text()+text
    client = '#include <com/sun/star/uno/RuntimeException.hpp>\n'+ole_table+loader+ole_call
    p = root/html_reader
    s = p.read_text()
    for old, method, count in (
            ('msfilter::rtfutil::StripMetafileHeader', 'strip', 3),
            ('msfilter::rtfutil::WriteHex', 'hex', 4),
            ('msfilter::rtfutil::ExtractOLE2FromObjdata', 'extract', 1),
            ('SvxMSDffManager::GetFilterNameFromClassID', 'filterName', 1),
            ('SvxMSDffManager::ExtractOwnStream', 'stream', 1)):
        s = once(s, old+'(', 'reqif251().'+method+'(', count)
    changes[p] = once(s, '#include <filter/msfilter/rtfutil.hxx>', client)
    p = root/html_plugin
    s = once(p.read_text(), '#include <filter/msfilter/msoleexp.hxx>', client)
    s = once(s, '            SvxMSExportOLEObjects aOLEExp(0);\n', '')
    changes[p] = once(s, 'aOLEExp.ExportOLEObject(', 'reqif251().write(')
    p = root/rtf_provider
    changes[p] = p.read_text()+ole_table+ole_api
    for mod in ('sw', 'sc', 'sd'):
        p = root/mod/('Library_'+mod+'.mk')
        s = p.read_text()
        # Draw discovers XML signature services via UNO. Do not pin the
        # service implementation in its document model at link time.
        extra = {'sd': ['icg', r'\$\(if \$\(ENABLE_NSS\),xmlsecurity\)'],
                 'sw': ['msfilter'], 'sc': []}
        for lib in ['textconversiondlgs', *extra[mod]]:
            s, n = re.subn(r'(?m)^[ \t]+'+lib+r'[ \t]+\\\n', '', s)
            if n != 1:
                raise ValueError((mod, lib))
        changes[p] = s
    p = root/'sw/Library_swui.mk'
    changes[p] = once(p.read_text(), '    msfilter \\\n', '')
    for p, text in changes.items():
        p.write_text(text)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
