"""Defer the native Chinese conversion dialog and Draw's CGM importer."""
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
    for mod in ('sw', 'sc', 'sd'):
        p = root/mod/('Library_'+mod+'.mk')
        s = p.read_text()
        for lib in (['textconversiondlgs', 'icg'] if mod == 'sd' else ['textconversiondlgs']):
            s, n = re.subn(r'(?m)^[ \t]+'+lib+r'[ \t]+\\\n', '', s)
            if n != 1:
                raise ValueError((mod, lib))
        changes[p] = s
    for p, text in changes.items():
        p.write_text(text)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
