# SPDX-License-Identifier: MPL-2.0
"""Share only the spelling of registry keys. Leave path resolution and layering live."""
from pathlib import Path
import runpy
import sys

here = Path(__file__).resolve().parent


def apply(root, registry):
    words = runpy.run_path(str(here/'registry-words251.py'))
    table = root/'registry-words251.hxx'
    prior = words['words'](registry)
    if table.read_text() != words['emit'](prior):
        raise ValueError('registry differs from the configured word index')
    keys = words['names'](registry)
    if len(keys) <= len(prior):
        raise ValueError('expected schema names')
    table.write_text(words['emit'](keys))

    def edit(file, old, new):
        path = root/file
        source = path.read_text()
        if source.count(old) != 1:
            raise ValueError(('review configuration name storage', file, old))
        path.write_text(source.replace(old, new))

    for parser in ('xcsparser.cxx', 'xcuparser.cxx'):
        edit(parser, '''    componentName_ = xmlreader::Span(buf.getStr(), buf.getLength()).
        convertFromUtf8();''', '''    componentName_ = valueParser_.shareName(xmlreader::Span(buf.getStr(), buf.getLength()));''')
    edit('data.hxx', '    static OUString fullTemplateName(',
         '''    static OUString name251(std::u16string_view text);

    static OUString fullTemplateName(''')
    edit('valueparser.cxx', 'static rtl_uString* find(xmlreader::Span const& text, unsigned hash) {',
         '''template<typename Span>
static rtl_uString* find(Span const& text, unsigned hash) {''')
    edit('valueparser.cxx', '// Four entries per bucket, most recently used first.',
         '''// Match the XML parser's hash and comparison for UTF-16 path components.
OUString Data::name251(std::u16string_view text) {
    if (!text.empty() && text.size() <= 128) {
        struct View { const char16_t* begin; sal_Int32 length; };
        View span{text.data(), static_cast<sal_Int32>(text.size())};
        auto hash = static_cast<unsigned>(rtl_ustr_hashCode_WithLength(span.begin, span.length));
        if (auto word = registry251::find(span, hash))
            return OUString(word);
    }
    return OUString(text);
}

// Four entries per bucket, most recently used first.''')
    edit('data.cxx', '#include <cassert>', '#include <cassert>\n#include <optional>')
    edit('data.cxx', '    OUStringBuffer buf(end - begin);',
         '''    auto plain = encoded.substr(begin, end - begin);
    if (plain.find('&') == std::u16string_view::npos) {
        *decoded = Data::name251(plain);
        return true;
    }
    OUStringBuffer buf(end - begin);''')
    edit('data.cxx', '    OUStringBuffer buf(128);', '''    if (std::u16string_view(name).find_first_of(u"&\\\"'") == std::u16string_view::npos)
        return OUString::Concat(templateName) + "['" + name + "']";
    OUStringBuffer buf(128);''')
    edit('data.cxx', '*name = path.copy(index, i - index);',
         '''// A whole name is already owned. Preserve copy()'s allocation-free case.
        *name = index == 0 && i == path.getLength()
            ? path : name251(std::u16string_view(path).substr(index, i - index));''')
    edit('data.cxx', '*templateName = path.copy(index, i - index);',
         '*templateName = name251(std::u16string_view(path).substr(index, i - index));')
    edit('data.cxx', '    return OUString::Concat(component) + ":" + name;',
         '''    // Test the two lengths independently before adding them on 32-bit hosts.
    if (component.size() < 128 && name.size() < 128 - component.size()) {
        char16_t text[128];
        auto p = std::copy(component.begin(), component.end(), text);
        *p++ = ':';
        p = std::copy(name.begin(), name.end(), p);
        return name251(std::u16string_view(text, p - text));
    }
    return OUString::Concat(component) + ":" + name;''')
    edit('data.cxx', '    OUStringBuffer canonic(128);',
         '''    // Without a selector the canonical path can only lose a final slash.
    // Keep validating and resolving every segment even when no output is needed.
    std::optional<OUStringBuffer> canonic;
    if (canonicRepresentation && pathRepresentation.indexOf('[') >= 0)
        canonic.emplace(pathRepresentation.getLength());''')
    edit('data.cxx', '''        if (canonicRepresentation != nullptr) {
            canonic.append("/" + createSegment(templateName, seg));
        }''', '''        if (canonic) {
            canonic->append('/');
            canonic->append(createSegment(templateName, seg));
        }''')
    edit('data.cxx', '                *canonicRepresentation = canonic.makeStringAndClear();',
         '''                if (canonic)
                    *canonicRepresentation = canonic->makeStringAndClear();
                else if (pathRepresentation[n - 1] == '/')
                    *canonicRepresentation = pathRepresentation.copy(0, n - 1);
                else
                    *canonicRepresentation = pathRepresentation;''')
    edit('data.cxx', '        OUString component = fullName.copy(0, colon);',
         '        OUString component = name251(std::u16string_view(fullName).substr(0, colon));')
    print(len(prior), 'registry words,', len(keys)-len(prior), 'additional schema names')


if __name__ == '__main__':
    apply(*map(Path, sys.argv[1:]))
