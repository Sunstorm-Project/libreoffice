# SPDX-License-Identifier: MPL-2.0
"""Extend the private registry parser after member-directory251."""
from pathlib import Path
import sys


def edit(root, file, *changes):
    path = root/file
    text = path.read_text()
    for before, after in changes:
        if text.count(before) != 1:
            raise ValueError((file, before))
        text = text.replace(before, after)
    path.write_text(text)


def apply(root):
    here = Path(__file__).parent
    read = (here/'schema-reader251.inc').read_text()
    load = (here/'schema-load251.inc').read_text()
    edit(root, 'xmlreader/xmlreader.hxx',
         ('    SAL_DLLPRIVATE Span record251', read+'\n    SAL_DLLPRIVATE Span record251'),
         ('        namespaces_.emplace_back(Span("oor"), 1);', '''        namespaces_.emplace_back(Span("oor"), 1);
        if (record.length >= 7 && std::string_view(record.begin, 7) == "<group ") {
            namespaces_.emplace_back(Span("xs"), 2);
            namespaces_.emplace_back(Span("xsi"), 3);
        }'''))
    edit(root, 'components.cxx', ('''                rtl::Reference<ParseManager> manager(
                    new ParseManager(url, new XcdParser(layer, deps, *this)));''',
        '''                rtl::Reference<XcdParser> parser(new XcdParser(layer, deps, *this));
                rtl::Reference<ParseManager> manager(new ParseManager(url, parser));
                parser->sourceFile251 = manager->source251();'''))
    edit(root, 'xcdparser.cxx', ('            nestedParser_ = new XcsParser(layer_, data_);',
        '''            auto* parser = new XcsParser(layer_, data_);
            parser->sourceFile251 = sourceFile251;
            nestedParser_ = parser;'''))
    edit(root, 'groupnode.hxx', ('    friend class XcuParser;', '''    friend class XcuParser;
    friend class XcsParser;
    void loadSchema251(FilterRecord251& record);'''))
    edit(root, 'xcuparser.cxx', (
        '        // Apply all layers to a detached copy.', '''        if (!record.schema.is()) {
            loadSchema251(record);
            record251_.reset();
            return;
        }
        // Apply all layers to a detached copy.'''),
        ('recursive filter record', 'recursive registry record'))
    edit(root, 'xcsparser.hxx', ('class SetNode;', 'struct RecordSource251;\nclass SetNode;'),
         ('    XcsParser(int layer, Data & data);', '''    XcsParser(int layer, Data & data);
    RecordSource251* sourceFile251 = nullptr;
private:
    friend class GroupNode;
    bool replay251 = false;'''))
    p = (root/'xcsparser.cxx').read_text()
    start = p.index('void XcsParser::handleGroup(')
    stop = p.index('void XcsParser::handleSet(', start)
    old = p[start:stop]
    new = old.replace('    bool hasName', '    sal_Int32 size251 = 0;\n    bool hasName')
    key = '        if (attrNsId == ParseManager::NAMESPACE_OOR && attrLn == "name") {'
    new = new.replace(key, '''        if (attrNsId == xmlreader::XmlReader::NAMESPACE_NONE && attrLn == "sst-schema251") {
            auto value = reader.getAttributeValue(true);
            if (size251 || value.length <= 0 || value.length > 5)
                throw css::uno::RuntimeException(u"invalid schema group length"_ustr);
            for (sal_Int32 j = 0; j < value.length; ++j) {
                unsigned digit = value.begin[j] - '0';
                if (digit > 9 || (!j && !digit))
                    throw css::uno::RuntimeException(u"invalid schema group digit"_ustr);
                size251 = size251 * 10 + digit;
            }
            continue;
        }
''' + key)
    assert new.endswith('            name));\n}\n\n') and 'sst-schema251' in new
    new = new[:-3] + '''    if (!size251) return;
    if (isTemplate || state_ != STATE_COMPONENT || elements_.size() != 2 || size251 > 65535)
        throw css::uno::RuntimeException(u"unexpected schema marker"_ustr);
    if (replay251) {
        replay251 = false;
        return;
    }
    if (!sourceFile251 || &sourceFile251->reader != &reader
        || !(reader.getUrl().endsWith("/main.xcd") || reader.getUrl().endsWith(".tree251")))
        throw css::uno::RuntimeException(u"unexpected schema source"_ustr);
    auto span = reader.schema251(size251);
    if (!span.is()) throw css::uno::RuntimeException(u"invalid schema span"_ustr);
    auto* group = static_cast<GroupNode*>(elements_.top().node.get());
    group->record251_.reset(new FilterRecord251{
        &data_, {}, {sourceFile251, span, valueParser_.getLayer(), {}}, false});
}

'''
    edit(root, 'xcsparser.cxx', (old, load+'\n'+new),
         ('#include <cassert>', '#include <cassert>\n#include <cstdio>\n#include <cstdlib>'))


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
