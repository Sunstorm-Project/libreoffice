"""Apply the indexed filter record reader to the private filter-leaves build."""
from pathlib import Path
import sys

here = Path(__file__).parent


def apply(src, include):
    def patch(name, old, new):
        path = src/name
        text = path.read_text()
        if text.count(old) != 1:
            raise ValueError((name, old))
        path.write_text(text.replace(old, new))

    # Header-only, hidden view helpers. Do not add fields or change existing
    # XML reader entry points. Borrowed views require the null-handle guard.
    xml = include/'xmlreader/xmlreader.hxx'
    impl = (include.parent/'xmlreader/source/xmlreader.cxx').read_text()
    if 'XmlReader::~XmlReader() {\n    if (!fileHandle_)\n        return;' not in impl:
        raise ValueError('review mapping ownership')
    (src/'xmlreader').mkdir()
    (src/'xmlreader/xmlreader.hxx').write_text('#include <string_view>\n'+xml.read_text())
    patch('xmlreader/xmlreader.hxx', '    ~XmlReader();',
          '    ~XmlReader();\n'+(here/'filter-reader251.inc').read_text())

    # Retain only the mapped reader, never a ParseManager or its dependency set.
    (src/'recordsource251.hxx').write_text('''#pragma once
#include <xmlreader/xmlreader.hxx>
#include <salhelper/simplereferenceobject.hxx>
namespace configmgr {
struct RecordSource251 final : salhelper::SimpleReferenceObject {
    xmlreader::XmlReader reader;
    explicit RecordSource251(OUString const& url): reader(url) {}
    RecordSource251(RecordSource251 const& source, xmlreader::Span span):
        reader(source.reader, span) {}
};
}
''')
    for name in ('parsemanager.hxx', 'groupnode.hxx','xcdparser.hxx','xcuparser.hxx'):
        patch(name, '#include <sal/config.h>', '#include <sal/config.h>\n#include "recordsource251.hxx"')
    patch('parsemanager.hxx', '    xmlreader::XmlReader reader_;',
          '''    void init251();
    rtl::Reference<RecordSource251> source251_;
    xmlreader::XmlReader& reader_;''')
    patch('parsemanager.hxx', '    bool parse(', '''    RecordSource251* source251() { return source251_.get(); }
    ParseManager(RecordSource251 const& source, xmlreader::Span span,
                 rtl::Reference<Parser> const& parser);
    bool parse(''')
    patch('parsemanager.cxx', '''   : reader_(url), parser_(parser), itemNamespaceId_(-1)
{
    assert(parser.is());''', '''   : source251_(new RecordSource251(url)), reader_(source251_->reader),
     parser_(parser), itemNamespaceId_(-1)
{
    init251();
}
ParseManager::ParseManager(RecordSource251 const& source, xmlreader::Span span,
                           rtl::Reference<Parser> const& parser)
   : source251_(new RecordSource251(source, span)), reader_(source251_->reader),
     parser_(parser), itemNamespaceId_(-1)
{
    init251();
}
void ParseManager::init251()
{
    assert(parser_.is());''')
    patch('components.cxx', '''                    manager = new ParseManager(
                        stat.getFileURL(),
                        new XcdParser(layer, processedDeps, data_));''',
          '''                    rtl::Reference<XcdParser> parser(new XcdParser(layer, processedDeps, data_));
                    manager = new ParseManager(stat.getFileURL(), parser);
                    parser->sourceFile251 = manager->source251();''')
    patch('xcdparser.hxx', '    XcdParser(', '''    RecordSource251* sourceFile251 = nullptr;
    XcdParser(''')
    patch('xcdparser.cxx', '            nestedParser_ = new XcuParser(layer_ + 1, data_, nullptr, nullptr, nullptr);',
          '''            auto* parser = new XcuParser(layer_ + 1, data_, nullptr, nullptr, nullptr);
            parser->sourceFile251 = sourceFile251;
            nestedParser_ = parser;''')
    patch('nodemap.hxx', '    void cloneInto(', '''    void take251(NodeMap& other) {
        assert(maImpl.empty() && !owner251 && !other.owner251);
        maImpl.swap(other.maImpl);
        clearCache();
        other.clearCache();
    }
    void cloneInto(''')
    patch('groupnode.hxx', 'class GroupNode : public Node', '''struct FilterPart251 {
    rtl::Reference<RecordSource251> source;
    xmlreader::Span span;
    int layer;
    std::unique_ptr<FilterPart251> next;
};
struct FilterRecord251 {
    Data* data;
    rtl::Reference<Node> schema;
    FilterPart251 first;
    bool loading;
};
class GroupNode : public Node''')
    patch('groupnode.hxx', '    NodeMap members_;', '''    friend class XcuParser;
    void loadRecord251();
    std::unique_ptr<FilterRecord251> record251_;
    NodeMap members_;''')
    patch('groupnode.cxx', '    if (members_.owner251)\n',
          '    if (record251_) const_cast<GroupNode*>(this)->loadRecord251();\n    if (members_.owner251)\n')
    patch('groupnode.cxx', '    if (members_.owner251) loadFont251();',
          '    if (record251_) loadRecord251();\n    if (members_.owner251) loadFont251();')
    patch('xcuparser.hxx', '    XcuParser(', '''    RecordSource251* sourceFile251 = nullptr;
    rtl::Reference<Node> recordTarget251;
    XcuParser(''')
    patch('xcuparser.hxx', '    static Operation parseOperation(', '''    bool deferRecord251(xmlreader::XmlReader&, sal_Int32, rtl::Reference<Node> const&,
                        NodeMap&, NodeMap::iterator, OUString const&, Operation, int, int);
    static Operation parseOperation(''')
    patch('xcuparser.cxx', '#include "data.hxx"', '#include <cstdio>\n#include <cstdlib>\n#include "data.hxx"')
    patch('xcuparser.cxx', 'XcuParser::~XcuParser() {}',
          'XcuParser::~XcuParser() {}\n'+(here/'filter-records251.inc').read_text())
    patch('xcuparser.cxx', '''    if (state_.empty()) {
        if (nsId == ParseManager::NAMESPACE_OOR &&''', '''    if (state_.empty()) {
        if (recordTarget251.is()) {
            if (nsId != xmlreader::XmlReader::NAMESPACE_NONE || name != "node")
                throw css::uno::RuntimeException(u"expected filter record"_ustr);
            state_.push(State::Modify(recordTarget251));
            recordTarget251.clear();
            return true;
        }
        if (nsId == ParseManager::NAMESPACE_OOR &&''')
    tag = 'void XcuParser::handleSetNode(xmlreader::XmlReader & reader, SetNode * set) {'
    patch('xcuparser.cxx', tag, tag+'\n    sal_Int32 size251 = 0;')
    path = src/'xcuparser.cxx'
    original = path.read_text()
    prefix, body = original.split(tag)
    start = '        if (attrNsId == ParseManager::NAMESPACE_OOR && attrLn == "name")'
    if start not in body:
        raise ValueError('missing set attribute parser')
    path.write_text(prefix+tag+body.replace(start, '''        if (attrNsId == xmlreader::XmlReader::NAMESPACE_NONE && attrLn == "sst-record251") {
            auto value = reader.getAttributeValue(true);
            if (size251 || value.length <= 0 || value.length > 5)
                throw css::uno::RuntimeException(u"invalid filter record length"_ustr);
            for (sal_Int32 j = 0; j < value.length; ++j) {
                unsigned digit = value.begin[j] - '0';
                if (digit > 9 || (!j && !digit))
                    throw css::uno::RuntimeException(u"invalid filter record digit"_ustr);
                size251 = size251 * 10 + digit;
            }
            continue;
        }
'''+start, 1))
    anchor = '    switch (op) {\n    case OPERATION_MODIFY:\n        if (i == members.end()) {'
    patch('xcuparser.cxx', anchor, '''    if (size251 && deferRecord251(reader, size251, tmpl, members, i, name,
                                    op, finalizedLayer, mandatoryLayer))
        return;
'''+anchor)


if __name__ == '__main__':
    apply(*map(Path, sys.argv[1:]))
