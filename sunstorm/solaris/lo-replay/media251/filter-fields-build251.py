# SPDX-License-Identifier: MPL-2.0
"""Extend the 349 configuration manager with packaged discovery field spans."""
from pathlib import Path
import sys


def apply(root):
    def edit(name, *pairs):
        path = root / name
        text = path.read_text()
        for before, after in pairs:
            if text.count(before) != 1:
                raise ValueError((name, before))
            text = text.replace(before, after)
        path.write_text(text)

    edit('data.hxx', ('expanded = 0, direct = 0;', 'expanded = 0, direct = 0, indexed = 0;'))
    edit('groupnode.hxx', ('    bool loading;', '    bool loading;\n    bool fields = false;'))
    edit('nodemap.hxx', ('    void take251(NodeMap& other) {', '''    // Inspect only the immutable schema snapshot. Iterators detach frozen defaults.
    Node const* defaultField251(OUString const& name) const {
        assert(!owner251);
        auto pos = maImpl.find(name);
        return pos == maImpl.end() ? nullptr : pos->second.get();
    }
    void take251(NodeMap& other) {'''))
    edit('valueparser.hxx', ('    RegistryText251 text251;', '''    css::uno::Any field251(Type, xmlreader::Span const&, bool semicolon);
    RegistryText251 text251;'''))
    edit('valueparser.cxx', ('ValueParser::~ValueParser() {}', '''ValueParser::~ValueParser() {}

css::uno::Any ValueParser::field251(Type type, xmlreader::Span const& value, bool semicolon)
{
    if (type == TYPE_STRING)
        return css::uno::Any(shareValue(value));
    return parseValue(semicolon ? ";"_ostr : OString(), value, type, *this);
}'''))
    edit('xcuparser.hxx', ('bool deferRecord251(xmlreader::XmlReader&, sal_Int32,',
                           'bool deferRecord251(xmlreader::XmlReader&, sal_Int32, bool,'))
    inc = Path(__file__).with_name('filter-fields251.inc').read_text()
    edit('xcuparser.cxx',
         ('    sal_Int32 size251 = 0;', '    sal_Int32 size251 = 0;\n    bool fields251 = false;'),
         ('''if (attrNsId == xmlreader::XmlReader::NAMESPACE_NONE && attrLn == "sst-record251") {
            auto value = reader.getAttributeValue(true);''',
          '''if (attrNsId == xmlreader::XmlReader::NAMESPACE_NONE
            && (attrLn == "sst-record251" || attrLn == "sst-fields251")) {
            fields251 = attrLn == "sst-fields251";
            auto value = reader.getAttributeValue(true);
            if (fields251) {
                for (sal_Int32 k = 0; k < value.length; ++k)
                    if (value.begin[k] == ':') { value.length = k; break; }
            }'''),
         ('deferRecord251(reader, size251, tmpl', 'deferRecord251(reader, size251, fields251, tmpl'),
         ('deferRecord251(xmlreader::XmlReader& reader, sal_Int32 size,',
          'deferRecord251(xmlreader::XmlReader& reader, sal_Int32 size, bool fields,'),
         ('&data_, seed251_, {sourceFile251, span, layer, {}}, false});',
          '&data_, seed251_, {sourceFile251, span, layer, {}}, false, fields});'),
         ('    record->standard = css::uno::Sequence<css::uno::Any>();',
          '''    // Only a verified, single UIName update leaves the field index valid.
    auto body = std::string_view(span.begin, span.length).substr(span.length - size - 7, size);
    record->fields = record->fields && fields && body.starts_with("<prop oor:name=\\"UIName\\"");
    for (size_t n = 1; record->fields && n < body.size(); ++n)
        if (body[n] == '<' && body.substr(n).starts_with("<prop")) record->fields = false;
    record->standard = css::uno::Sequence<css::uno::Any>();'''),
         ('void GroupNode::loadRecord251(', inc + '\nvoid GroupNode::loadRecord251('),
         ('        // Apply all layers to a detached copy.', '''        if (names && record.fields && standardFields251(record, *names)) {
            record.loading = false;
            auto& stats = record.data->discovery251;
            if (names->getLength() == 4) ++stats.filters;
            else ++stats.types;
            return;
        }
        // Apply all layers to a detached copy.'''),
         ('filters, types, reuse, expanded, direct);', '''filters, types, reuse, expanded, direct);
    if (std::getenv("SST251_UI_TRACE") && indexed)
        std::fprintf(stderr, "discovery251 indexed=%u\\n", indexed);'''))


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
