"""Reuse decoded configuration text across deferred filter fragments only."""
from pathlib import Path
import sys


def edit(folder, name, changes):
    path = folder/name
    text = path.read_text()
    for old, new in changes:
        if text.count(old) != 1:
            raise ValueError('review '+name+' around '+old)
        text = text.replace(old,new)
    path.write_text(text)


def apply(folder):
    header = 'registry-text251.hxx'
    target = folder/header
    if target.exists():
        raise ValueError('registry text helper already installed')
    target.write_bytes(Path(__file__).with_name(header).read_bytes())
    include = '#include <rtl/ustring.hxx>'
    both = (include, include+'\n#include "registry-text251.hxx"')
    edit(folder, 'data.hxx', [both,('    Data();',
                                     '    Data();\n    RecordText251 recordText251;')])
    edit(folder, 'valueparser.hxx', [both,
        ('    OUString recentNames_[64];\n    OUString recentValues_[128];',''),
        ('    Type type_;','    RegistryText251 text251;\n    Type type_;')])
    edit(folder, 'valueparser.cxx', [
        ('text, recentNames_, 15, 128','text, text251.nameSlots(), 15, 128'),
        ('text, recentValues_, 31, 1024','text, text251.valueSlots(), 31, 1024')])
    edit(folder, 'xcuparser.hxx', [
        ('class XcuParser: public Parser {',
         'class XcuParser: public Parser {\n    friend class GroupNode;')])
    edit(folder, 'xcuparser.cxx', [
        ('        for (auto* part = &record.first; part; part = part->next.get()) {',
         '''        auto text = record.data->recordText251.take();
        for (auto* part = &record.first; part; part = part->next.get()) {'''),
        ('            parser->recordTarget251 = node;',
         '''            parser->recordTarget251 = node;
            parser->valueParser_.text251 = std::move(text);'''),
        ('        }\n        if (std::getenv("SST251_UI_TRACE"))',
         '''            text = std::move(parser->valueParser_.text251);
        }
        record.data->recordText251.put(std::move(text));
        if (std::getenv("SST251_UI_TRACE"))''')])


if __name__ == '__main__':
    apply(Path(sys.argv[1]))
