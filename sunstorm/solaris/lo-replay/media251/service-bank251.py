# SPDX-License-Identifier: MPL-2.0
"""Share immutable service spellings. XML alone registers live providers."""
from collections import Counter
from pathlib import Path
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent


def dictionary(program):
    names = set()
    for part in ('services.rdb', 'services/services.rdb'):
        root = ET.parse(program/part).getroot()
        for component in root:
            for impl in component:
                for record in (impl, *impl):
                    names.add(record.attrib['name'])
    if not names or not all(s.isascii() and 0 < len(s) <= 255 for s in names):
        raise ValueError('review bootstrap spellings')
    # Prefix references cost one byte per spelling, including literals.
    def stem(name):
        return name[:name.rfind('.')+1]

    counts = Counter(stem(s) for s in names)
    order = sorted(counts, key=lambda s: (-(counts[s]-1)*len(s), s))
    prefixes = {s: i+1 for i, s in enumerate(
        [s for s in order if (counts[s]-1)*len(s) > 3][:255])}
    offsets, data = [0], bytearray()
    for prefix in prefixes:
        offsets.append(len(data)+1)
        data.append(len(prefix))
        data.extend(prefix.encode('ascii'))
    buckets = [[] for _ in range(1024)]
    for name in sorted(names):
        h = len(name)
        for c in name:
            h = (31*h + ord(c)) & 0xffffffff
        buckets[(h ^ (h >> 16)) & 1023].append(name)
    starts = []
    for bucket in buckets:
        starts.append(len(data))
        for name in bucket:
            prefix = stem(name)
            code = prefixes.get(prefix, 0)
            tail = name[len(prefix):] if code else name
            data.extend([code, len(tail)])
            data.extend(tail.encode('ascii'))
    starts.append(len(data))
    if len(data) > 65535:
        raise ValueError('review 16-bit service name offsets')
    return data, offsets, starts


def tables(program):
    data, offsets, starts = dictionary(program)

    def array(t, name, values):
        body = ['        '+','.join(map(str,values[i:i+20]))+',' for i in range(0,len(values),20)]
        return '\n'.join(['    static constexpr unsigned '+t+' '+name+'[] = {', *body, '    };'])

    return '\n'.join([array('char', 'bytes', data), array('short', 'prefixes', offsets),
                      array('short', 'starts', starts), ''])


def catalog(program):
    text = (here.parent/'service-catalog.inc').read_text()

    def replace(a, b):
        nonlocal text
        if text.count(a) != 1:
            raise ValueError('review catalog anchor '+a[:64])
        text = text.replace(a, b)

    def section(first, last, body):
        if text.count(first) != 1 or text.count(last) != 1:
            raise ValueError('review catalog section '+first)
        replace(text[text.index(first):text.index(last)], body)

    section('    // A bootstrap slot', '    // Until first use,', '''    // Most bootstrap records fit three 16-bit fields. Owner 3
    // cannot be a row and kind. In that case the two other fields
    // form a full index into the uncommon registration list.
    struct Cell {
        unsigned short key, owner, next;
        Index extension() const { return key | (Index(next) << 16); }
    };
    static_assert(sizeof(Cell) == 6);
    std::vector<Slot> extended;
    Slot slot(Index i) const {
        const auto c = slots[i];
        return c.owner == 3 ? extended[c.extension()] : Slot{c.key, c.owner, c.next};
    }
    Cell cell(Name key, Index owner, Index next) {
        if (key <= 65535 && owner <= 65535 && next <= 65535)
            return {static_cast<unsigned short>(key), static_cast<unsigned short>(owner),
                    static_cast<unsigned short>(next)};
        Index i = extended.size();
        if (i > 0xffffffffu) throw std::bad_alloc();
        extended.push_back({key, owner, next});
        return {static_cast<unsigned short>(i), 3, static_cast<unsigned short>(i >> 16)};
    }
''')
    section('    // A prefix is the part', '    std::vector<OUString> wide;',
            tables(program)+'''    Index asciiBytes = 0;
    static constexpr Index prefixCount = sizeof(prefixes)/sizeof(prefixes[0])-1;
''')
    replace('        bytes.reserve(36864);\n', '')
    section('    unsigned prefix(', '    OUString text(Name key)', '''    // The immutable dictionary and the mutable registry use one hash.
    // Only a full comparison can identify an entry in either table.
    static unsigned bucket(std::u16string_view value) {
        unsigned h = static_cast<unsigned>(value.size());
        for (char16_t c : value) h = 31*h + c;
        return (h ^ (h >> 16)) & 1023;
    }
    Name save(std::u16string_view value, unsigned b) {
        if (value.size() <= 255) {
            for (Index k = starts[b]; k < starts[b+1]; k += 2 + bytes[k+1]) {
                if (equal(k, value)) {
                    asciiBytes += value.size();
                    return k;
                }
            }
        }
        if (std::all_of(value.begin(), value.end(), [](char16_t c) { return c < 128; }))
            asciiBytes += value.size();
        // Own arbitrary XML overrides before the parser advances.
        wide.emplace_back(value.data(), static_cast<sal_Int32>(value.size()));
        return sizeof(bytes) + wide.size()-1;
    }
''')
    replace('    Index heads[2048] = {};', '    Index tails[1024] = {};')
    section('    struct Row {', '    static constexpr unsigned char bytes', '''    struct Row {
        Implementation::Origin origin;
        Index detail;
        unsigned short first;
        Implementation::Form form;
        bool single : 1;
        bool retired : 1;
        bool opened : 1;
    };
#if defined(SPARC)
    static_assert(sizeof(Row) == 12);
#endif

''')
    section('    static unsigned bucket(OUString', '    Row* named(',
            (here/'service-chains251.inc').read_text())
    for method in ('bool equal(Name key, ', 'bool insert('):
        replace(method+'OUString const& name', method+'std::u16string_view name')
    replace('n+m != name.getLength()', 'static_cast<std::size_t>(n+m) != name.size()')
    replace('rows.push_back({slots.size(), origin, 0, Implementation::Form::Explicit, single, false, false});',
            '''const auto first = static_cast<unsigned short>(std::min<Index>(slots.size(), 65535));
        rows.push_back({origin, 0, first, Implementation::Form::Explicit, single, false, false});''')
    replace('auto id = text(slot(row.first).name);',
            'const Index begin = firstSlot(index);\n        auto id = text(slot(begin).name);')
    replace('std::move(symbol), row.single);', 'std::move(symbol), bool(row.single));')
    replace('Index i = row.first+1', 'Index i = begin+1')
    replace('''for (Index i = heads[bucket(name)]; i; i = slot(i-1).next) {
            const Slot& s = slot(i-1);''',
            '''for (auto it = chain(tails[bucket(name)]); it.current;) {
            const Slot s = it.take();''')
    for before, after, count in (
            ('        order(true);\n', '', 3),
            ('for (Index i = heads[bucket(name)]; i;) {\n            auto s = slot(i-1);',
             'for (auto it = chain(tails[bucket(name)]); it.current;) {\n            auto s = it.take();', 2),
            ('            i = s.next;\n        }\n        if (auto it = data.services',
             '        }\n        if (auto it = data.services', 2)):
        if text.count(before) != count:
            raise ValueError('review catalog chain consumer '+before)
        text = text.replace(before, after)
    for suffix in (';', ' == name;'):
        replace('if (key & 1)\n            return wide[key >> 1]'+suffix+'\n        Index at = key >> 1;',
                'if (key >= sizeof(bytes))\n            return wide[key-sizeof(bytes)]'+suffix+
                '\n        Index at = key;')
    replace('storage251 %s %lu %lu %lu %lu %lu %lu', 'storage251 %s %lu %lu %lu 0 %lu %lu ordered')
    replace('static_cast<unsigned long>(bytes.size()),', 'static_cast<unsigned long>(sizeof(bytes)),')
    replace('                static_cast<unsigned long>(bytes.capacity()),\n','')
    return text


def parser(text):
    def replace(a, b):
        nonlocal text
        if text.count(a) != 1:
            raise ValueError('review service parser '+a[:72])
        text = text.replace(a, b)

    name = (here/'service-attribute251.inc').read_text()
    replace('class Parser {', name+'\nclass Parser {')
    replace('    OUString currentName251_;\n', '')
    replace('    OUString getNameAttribute();', '    void getNameAttribute(RegistrationName251& attribute);')
    replace('    OUString attrName;\n    OString attrConstructor;',
            '    RegistrationName251 attribute;\n    OString attrConstructor;')
    replace('attrName = reader_.getAttributeValue(false).convertFromUtf8();',
            'attribute.read(reader_.getAttributeValue(false), bool(data_->catalog251));')
    replace('    currentName251_ = attrName;\n', '')
    replace('catalog251->insert(attrName,', 'catalog251->insert(attribute.view(),')
    replace('    } else {\n        implementation_ =\n',
            '    } else {\n        auto const& attrName = attribute.owned;\n        implementation_ =\n')
    replace('+ attrName\n', '+ OUString(attribute.view())\n')
    for kind in ('Service', 'Singleton'):
        replace(f'''    OUString name(getNameAttribute());
    if (data_->catalog251) {{
        data_->catalog251->append(name, cppuhelper::ServiceManager::Data::Catalog251::{kind});
        return;
    }}''', f'''    RegistrationName251 attribute;
    getNameAttribute(attribute);
    if (data_->catalog251) {{
        data_->catalog251->append(attribute.view(), cppuhelper::ServiceManager::Data::Catalog251::{kind});
        return;
    }}
    auto const& name = attribute.owned;''')
    replace('OUString Parser::getNameAttribute() {\n    OUString attrName;',
            'void Parser::getNameAttribute(RegistrationName251& attribute) {')
    start = text.index('        auto const& id = currentName251_;')
    end = text.index('        if (attrName.isEmpty())', start)
    replace(text[start:end], '        attribute.read(bytes, bool(data_->catalog251));\n')
    replace('    return attrName;\n}', '}')
    if text.count('attrName.isEmpty()') != 6:
        raise ValueError('review parser name validation')
    return text.replace('attrName.isEmpty()', 'attribute.empty()')


def generate(program, source, target):
    text = source.read_text()
    original = (here.parent/'service-catalog.inc').read_text()
    if text.count(original) != 1:
        raise ValueError('review original service manager')
    target.write_text(parser(text.replace(original, catalog(program))))


def verify(program):
    """Check all three tables in the final SPARC image against the shipped XML."""
    import struct
    helper = (program/'libuno_cppuhelpergcc3.so.3').read_bytes()
    data, offsets, starts = dictionary(program)
    for section in (data, *(struct.pack('>'+str(len(w))+'H', *w) for w in (offsets, starts))):
        if helper.count(section) != 1:
            raise ValueError('review installed service name bank')
    print(len(data), 'service name bytes,', len(offsets)-1, 'shared prefixes')
