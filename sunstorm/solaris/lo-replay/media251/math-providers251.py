"""Prepare private Solaris formula sources. Keep native MathML independent of MS formats."""
from pathlib import Path
import sys


def change(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(old)
    return text.replace(old, new)


loader = '''
#include <osl/module.hxx>
#include <com/sun/star/uno/DeploymentException.hpp>
namespace {
void mathAnchor251() {}
template<typename Fn> Fn mathEntry251(const char* file, const char* entry)
{
    osl::Module module;
    if (!module.loadRelative(mathAnchor251, file, SAL_LOADMODULE_NOW))
        throw css::uno::DeploymentException(u"Cannot load formula provider "_ustr
                                          + OUString::createFromAscii(file));
    auto fn = reinterpret_cast<Fn>(module.getFunctionSymbol(entry));
    if (!fn)
        throw css::uno::DeploymentException(u"Missing formula function "_ustr
                                          + OUString::createFromAscii(entry));
    module.release();
    return fn;
}
}
'''


def prepare(src, out):
    sm = src/'starmath/source'
    # Keep the upstream class declaration identical across all modules. The
    # sole constructor caller is SmModel. Move the definition with that caller.
    implementation = (src/'oox/source/mathml/imexport.cxx').read_text()
    constructor = 'FormulaImExportBase::FormulaImExportBase()\n{\n}'
    (out/'imexport.cxx').write_text(change(implementation, constructor, ''))
    (out/'unomodel.cxx').write_text((sm/'unomodel.cxx').read_text()
                                    + '\nnamespace oox {\n' + constructor + '\n}\n')

    # Pass the existing escaping routine by address. Each import has its own
    # callback and nested imports need no global parser or mutable hook.
    h = (sm/'ooxmlimport.hxx').read_text()
    h = change(h, '    explicit SmOoxmlImport( oox::formulaimport::XmlStream& stream );',
               '''    using Escape = OUString (*)(const OUString&, bool);
    SmOoxmlImport(oox::formulaimport::XmlStream& stream, Escape escape);''')
    h = change(h, '    static OUString handleSetString', '    Escape const m_escape;\n    OUString handleSetString')
    (out/'ooxmlimport.hxx').write_text(h)
    reader = change((sm/'ooxmlimport.cxx').read_text(),
                    'SmOoxmlImport::SmOoxmlImport( oox::formulaimport::XmlStream& s )\n    : m_rStream( s )',
                    'SmOoxmlImport::SmOoxmlImport(XmlStream& s, Escape escape)\n    : m_escape(escape), m_rStream(s)')
    reader = change(reader, 'encloseOrEscapeLiteral(', 'm_escape(', 2)
    reader += '''
extern "C" SAL_DLLPUBLIC_EXPORT void sst_math_read_v1(
    oox::formulaimport::XmlStream& stream, SmOoxmlImport::Escape escape, OUString& text)
{
    text = SmOoxmlImport(stream, escape).ConvertToStarMath();
}
'''
    (out/'ooxmlimport.cxx').write_text(reader)
    doc = change((sm/'document.cxx').read_text(), '#include "ooxmlimport.hxx"',
                 '#include <parse5.hxx>\n' + loader)
    doc = change(doc, '''    SmOoxmlImport aEquation( stream );
    SetText( aEquation.ConvertToStarMath());''', '''    using Read = void (*)(oox::formulaimport::XmlStream&, decltype(&encloseOrEscapeLiteral), OUString&);
    static const auto read = mathEntry251<Read>("libsstmathread.so", "sst_math_read_v1");
    OUString text;
    read(stream, &encloseOrEscapeLiteral, text);
    SetText(text);''')
    (out/'document.cxx').write_text(doc)
    rtf = change((sm/'rtfexport.cxx').read_text(), 'msfilter::rtfutil::OutString(', 'mathRtf251(', 3)
    include = '#include <filter/msfilter/rtfutil.hxx>'
    rtf = change(rtf, include, include + loader + '''
namespace {
OString mathRtf251(std::u16string_view text, rtl_TextEncoding encoding)
{
    static const auto convert = mathEntry251<decltype(&msfilter::rtfutil::OutString)>(
        "libmsfilterlo.so", "_ZN8msfilter7rtfutil9OutStringESt17basic_string_viewIDsSt11char_traitsIDsEEtb");
    return convert(text, encoding, true);
}
}
''')
    (out/'rtfexport.cxx').write_text(rtf)


if __name__ == '__main__':
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
