"""Share repeated schema keys and parsed string values only for the lifetime of a parser."""
from pathlib import Path
import sys



def share_values(header, source):
    """Share decoded strings before constructing an Any or a sequence."""
    def replace(text, anchor, replacement):
        if text.count(anchor) != 1:
            raise ValueError(anchor)
        return text.replace(anchor, replacement)

    header = replace(header, '    int layer_;', '''    OUString recentValues_[128];
    int layer_;''')
    anchor = '    int getLayer() const { return layer_;}'
    header = replace(header, anchor, anchor + '''

    void shareValue(OUString & value) {
        if (value.isEmpty() || value.getLength() > 1024)
            return;
        auto & prior = recentValues_[static_cast<unsigned>(value.hashCode()) & 127];
        if (prior == value)
            value = prior;
        else
            prior = value;
    }''')
    source = replace(source, '#include <cassert>', '#include <cassert>\n#include <type_traits>')
    # Pass the parser explicitly. Non-string instantiations do no cache work.
    for method, params in [('parseSingleValue', ''), ('parseListValue', 'OString const & separator, ')]:
        signature = method + '(\n    ' + params + 'xmlreader::Span const & text)'
        source = replace(source, signature, signature[:-1]+', ValueParser & parser)')
    for line in ('    return css::uno::Any(val);', '            seq.push_back(val);'):
        pad = line[:len(line)-len(line.lstrip())]
        source = replace(source, line, pad+'if constexpr (std::is_same_v<T, OUString>)\n'
                         +pad+'    parser.shareValue(val);\n'+line)
    signature = 'OString const & separator, xmlreader::Span const & text, Type type)'
    source = replace(source, signature, signature[:-1]+', ValueParser & parser)')
    start = source.index('    switch (type) {')
    end = source.index('    default:', start)
    body = source[start:end]
    if body.count('text);') != 14:
        raise ValueError('unexpected scalar/list dispatch')
    source = source[:start]+body.replace('text);', 'text, parser);')+source[end:]
    for args in ('separator_, pad_.get(), type_', 'OString(), pad_.get(), elementType(type_)'):
        source = replace(source, 'parseValue('+args+')', 'parseValue('+args+', *this)')
    return header, source


def adapt(folder):
    header = folder / 'valueparser.hxx'
    text = header.read_text()
    anchor = '    int getLayer() const { return layer_;}'
    field = '    int layer_;'
    if text.count(anchor) != 1 or text.count(field) != 1:
        raise ValueError(header)
    text = text.replace(anchor, anchor + '''

    // Exact matches only. Map entries keep their own reference on eviction.
    OUString shareName(OUString name) {
        if (!name.isEmpty() && name.getLength() <= 128) {
            auto & prior = recentNames_[static_cast<unsigned>(name.hashCode()) & 63];
            if (prior == name)
                return prior;
            prior = name;
        }
        return name;
    }''').replace(field, '    OUString recentNames_[64];\n' + field)
    source = folder / 'valueparser.cxx'
    text, values = share_values(text, source.read_text())
    updates = {header: text, source: values}
    for file in ('xcsparser.cxx', 'xcuparser.cxx'):
        path = folder / file
        text = path.read_text()
        expr = 'reader.getAttributeValue(false).convertFromUtf8()'
        old = '            name = ' + expr + ';'
        if text.count(old) != 4:
            raise ValueError(file)
        updates[path] = text.replace(old, '            name = valueParser_.shareName(' + expr + ');')
    for path, text in updates.items():
        path.write_text(text)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]) / 'configmgr/source')
