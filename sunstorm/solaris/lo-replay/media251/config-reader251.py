# SPDX-License-Identifier: MPL-2.0
"""Share decoding between normal XML and indexed fields. Borrow text slots on a miss."""
from pathlib import Path
import sys


def change(text, old, new, count=1):
    if text.count(old)!=count:
        raise ValueError(('review indexed field decoder',old,count))
    return text.replace(old,new)


def apply(root):
    header = root/'valueparser.hxx'
    source = root/'valueparser.cxx'
    records = root/'xcuparser.cxx'
    h, s, r = (p.read_text() for p in (header,source,records))
    start = h.index('    OUString shareValue(')
    stop = h.index('    Type type_;',start)
    fields = h[start:stop]
    if fields.count(';')!=4 or 'RegistryText251 text251;' not in fields:
        raise ValueError('review text fields')
    h = change(h,fields,'')
    h = change(h,'class ValueParser {','''// An indexed property needs conversion, not SAX state. A normal parser
// owns private slots. A field scan acquires the registry slots only if
// a literal misses, or if a flags list requires a sequence lookup.
class ValueReader251 {
    RecordText251* pending251;
public:
    explicit ValueReader251(RecordText251* pool = nullptr): pending251(pool) {}
    ValueReader251(const ValueReader251&) = delete;
    ValueReader251& operator=(const ValueReader251&) = delete;
    RegistryText251& storage251() {
        if (pending251) {
            text251 = pending251->take();
            pending251 = nullptr;
        }
        return text251;
    }
    void finish251(RecordText251& pool) {
        if (!pending251)
            pool.put(std::move(text251));
    }
''' + fields + '''};

class ValueParser : public ValueReader251 {''')
    s = change(s,'RegistryText251& storage,','ValueReader251& reader,')
    s = change(s,'auto slots = [&] { return name ? storage.nameSlots() : storage.valueSlots(); };',
               '''auto slots = [&] {
        auto& storage = reader.storage251();
        return name ? storage.nameSlots() : storage.valueSlots();
    };''')
    for fn in ('shareName','shareValue','field251'):
        s = change(s,'ValueParser::'+fn+'(', 'ValueReader251::'+fn+'(')
    s = change(s,'sharedText251(text, text251,','sharedText251(text, *this,',2)
    s = change(s,'ValueParser & parser)', 'ValueReader251 & parser)',4)
    r = change(r,'flagList251(ValueParser& parser,','flagList251(ValueReader251& parser,')
    r = change(r,'auto& slots = parser.text251.flags;', 'auto& slots = parser.storage251().flags;')
    r = change(r,'''    ValueParser parser(part.context->layer);
    parser.text251 = record.first.context->data->recordText251.take();''',
               '''    auto& pool = part.context->data->recordText251;
    ValueReader251 parser(&pool);''')
    r = change(r,'    record.first.context->data->recordText251.put(std::move(parser.text251));',
               '    parser.finish251(pool);')
    r = change(r,'''        ValueParser parser(layer);
        auto& pool = part.context->data->recordText251;
        parser.text251 = pool.take();''','''        auto& pool = part.context->data->recordText251;
        ValueReader251 parser(&pool);''')
    r = change(r,'        pool.put(std::move(parser.text251));','        parser.finish251(pool);')
    for p,data in ((header,h),(source,s),(records,r)):
        p.write_text(data)


if __name__=='__main__':
    apply(Path(sys.argv[1]))
