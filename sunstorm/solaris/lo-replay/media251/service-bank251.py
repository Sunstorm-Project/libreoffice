# SPDX-License-Identifier: MPL-2.0
"""Share immutable service spellings. XML alone registers live providers."""
from collections import Counter
import runpy
from pathlib import Path
import xml.etree.ElementTree as ET

here = Path(__file__).resolve().parent


def dictionary(program):
    names = {}
    for part in ('services.rdb', 'services/services.rdb'):
        root = ET.parse(program/part).getroot()
        for component in root:
            for impl in component:
                for record in (impl, *impl):
                    names[record.attrib['name']] = None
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
    # The XML reader checks these in registration order. Keep first uses
    # adjacent and let the existing installed chains index arbitrary names.
    keys = {}
    for name in names:
        h = len(name)
        for c in name:
            h = (31*h + ord(c)) & 0xffffffff
        keys[name] = (len(data), (h ^ (h >> 16)) & 1023)
        prefix = stem(name)
        code = prefixes.get(prefix, 0)
        tail = name[len(prefix):] if code else name
        data.extend([code, len(tail)])
        data.extend(tail.encode('ascii'))
    if len(data) > 65535:
        raise ValueError('review 16-bit service name offsets')
    return data, offsets, keys


def factory_prefixes(program, *, recipes=False):
    """Only spelling fragments are shared. XML still selects the constructor."""
    buckets = [set() for _ in range(128)]
    symbols = []
    suffix = b'_get_implementation'
    for part in ('services.rdb', 'services/services.rdb'):
        for component in ET.parse(program/part).getroot():
            for impl in component:
                symbol = impl.get('constructor', '').encode('utf-8')
                name = impl.attrib['name'].replace('.', '_').encode('ascii')
                if not symbol or symbol in (name, name+suffix):
                    symbols.append(0 if not symbol else 8190 + int(symbol!=name))
                    continue
                prefix = symbol.removesuffix(suffix)
                n = 0
                while n < min(len(prefix), len(name), 127) and prefix[-1-n] == name[-1-n]:
                    n += 1
                prefix = prefix[:len(prefix)-n]
                if len(prefix) <= 255:
                    tail = n | (128 if symbol.endswith(suffix) else 0)
                    tag = (len(prefix) ^ prefix[-1] ^ (prefix[0] << 1)) if prefix else 0
                    buckets[(tag ^ tail) & 127].add((prefix,tail))
                    symbols.append((prefix,tail))
                elif recipes:
                    raise ValueError('review explicit installed constructor')
    data, starts = bytearray(), []
    keys = {}
    for bucket in buckets:
        starts.append(len(data))
        for prefix,tail in sorted(bucket):
            keys[prefix,tail] = len(data)+1
            data.extend((len(prefix),tail))
            data.extend(prefix)
    starts.append(len(data))
    if not data or len(data) > 8191:
        raise ValueError('review factory prefix table')
    if recipes:
        if len(data)>=8190:
            raise ValueError('review compact constructor width')
        return [keys[k] if isinstance(k,tuple) else k for k in symbols]
    return data, starts


def origins(program):
    """Position is only a hint. The parser also checks every URI byte."""
    import re
    data = bytearray([0])
    offsets = []
    for part,variable in [('services.rdb','URE_INTERNAL_LIB_DIR'),('services/services.rdb','LO_LIB_DIR')]:
        prefix = 'vnd.sun.star.expand:$'+variable+'/'
        for component in ET.parse(program/part).getroot():
            uri = component.attrib['uri']
            leaf = uri.removeprefix(prefix)
            if leaf==uri or not re.fullmatch(r'lib[A-Za-z0-9_.+-]+',leaf) or len(leaf)>255:
                offsets.append(0)
                continue
            offsets.append(len(data))
            data.append(len(leaf))
            data.extend(leaf.encode('ascii'))
        if part=='services.rdb':
            boundary = len(offsets)
    if len(data)>65535 or len(offsets)>65535:
        raise ValueError('review component address offsets')
    return data,offsets,boundary


def origin_peers(libs, locations, boundary):
    """Link equal installed URIs in registry order without changing their slots."""
    groups = {}
    for i, start in enumerate(locations):
        if start:
            key = (i < boundary, bytes(libs[start+1:start+1+libs[start]]))
            groups.setdefault(key, []).append(i)
    peers = list(range(len(locations)))
    for group in groups.values():
        for first, second in zip(group, group[1:]+group[:1], strict=True):
            peers[first] = second
    return peers


def tables(program):
    libs,locations,boundary = origins(program)
    peers = origin_peers(libs,locations,boundary)
    factory, factory_starts = factory_prefixes(program)
    data, offsets, _ = dictionary(program)

    def array(t, name, values):
        body = ['        '+','.join(map(str,values[i:i+20]))+',' for i in range(0,len(values),20)]
        return '\n'.join(['    static constexpr unsigned '+t+' '+name+'[] = {', *body, '    };'])

    return '\n'.join([array('char', 'bytes', data), array('short', 'prefixes', offsets),
                      array('char', 'factoryBytes', factory),
                      array('short', 'factoryStarts', factory_starts),
                      array('char','originBytes251',libs),array('short','originOffsets251',locations),
                      array('char' if len(peers)<=256 else 'short','originPeer251',peers),
                      f'    static constexpr Index ureCount251 = {boundary};',''])


def registration_cells(program, collision=False):
    """Compile only the order, spelling and kind. XML supplies all providers."""
    _, _, keys = dictionary(program)
    seen, services, implementations = set(), set(), set()
    cells, chains = [], {}
    for part in ('services.rdb', 'services/services.rdb'):
        for component in ET.parse(program/part).getroot():
            for impl in component:
                row = len(implementations)
                if impl.attrib['name'] in implementations or row >= 16384:
                    raise ValueError('review service implementation order')
                implementations.add(impl.attrib['name'])
                for record in (impl, *impl):
                    kind = {'implementation': 0, 'service': 1, 'singleton': 2}[record.tag.rsplit('}',1)[-1]]
                    name = record.attrib['name']
                    key, group = keys[name]
                    if collision:
                        group = 0
                    flags = 0 if key in seen else 0x8000
                    seen.add(key)
                    if kind == 1 and key not in services:
                        flags |= 0x4000
                        services.add(key)
                    cells.append([key, row*4+kind, flags])
                    chains.setdefault(group, []).append(len(cells))
    if not 0 < len(cells) < 0x4000:
        raise ValueError('review service link width')
    for chain in chains.values():
        for current, following in zip(chain, chain[1:]+chain[:1]):
            cells[current-1][2] |= following
    tails = [0]*1024
    for group, chain in chains.items():
        tails[group] = chain[-1]
    return cells, tails


def catalog(program, collision=False):
    text = (here.parent/'service-catalog.inc').read_text()
    cells, directory = registration_cells(program, collision)

    def replace(a, b):
        nonlocal text
        if text.count(a) != 1:
            raise ValueError('review catalog anchor '+a[:64])
        text = text.replace(a, b)

    def section(first, last, body):
        if text.count(first) != 1 or text.count(last) != 1:
            raise ValueError('review catalog section '+first)
        replace(text[text.index(first):text.index(last)], body)

    replace('A row consumes more than four bytes', 'A row consumes four bytes')
    section('    // A bootstrap slot', '    // Until first use,', '''    // Most bootstrap records fit three 16-bit fields. Owner 3
    // cannot be a row and kind. In that case the two other fields
    // form a full index into the uncommon registration list.
    struct Cell {
        unsigned short key, owner, next;
        Index extension() const { return key | (Index(next) << 16); }
    };
    static_assert(sizeof(Cell) == 6);
    std::vector<Slot> extended;
    static constexpr Cell installed251[] = {
''' + ''.join('        {%d,%d,%d},\n' % tuple(cell) for cell in cells) + '''    };
    static constexpr unsigned short installedTails251[] = {
''' + ''.join('        '+','.join(map(str,directory[i:i+16]))+',\n'
              for i in range(0,len(directory),16)) + '''    };
    static constexpr Index limit251 = sizeof(installed251)/sizeof(Cell);
    Index shared251 = 0;
    Index count251() const { return shared251 + slots.size(); }
    Index tail251(unsigned group) const {
        if (!shared251) return tails.get(group);
        Index last = installedTails251[group];
        if (last <= shared251) return last;
        // Follow the circular chain from the oldest through the last
        // visible record. Only a partial registry needs this walk.
        Index current = installed251[last-1].next & 0x3fff;
        if (current > shared251) return 0;
        for (;;) {
            Index next = installed251[current-1].next & 0x3fff;
            if (next > shared251) return current;
            current = next;
        }
    }
    // Sequential readers only consume key and owner. A chain cursor
    // checks the published tail before following the raw forward link.
    Slot record251(Index i) const {
        if (shared251) {
            assert(i < shared251);
            auto const& c = installed251[i];
            return {c.key, c.owner, Index(c.next & 0x3fff)};
        }
        const auto c = slots[i];
        return c.owner == 3 ? extended[c.extension()] : Slot{c.key, c.owner, c.next};
    }
    Slot slot(Index i) const {
        auto s = record251(i);
        if (shared251)
            while (s.next > shared251)
                s.next = installed251[s.next-1].next & 0x3fff;
        return s;
    }
    void detach251() {
        if (!shared251) return;
        slots.reserve(limit251+1);
        tails.prepare(shared251);
        for (unsigned group = 0; group < 1024; ++group)
            tails.set(group, tail251(group));
        for (Index i = 0; i < shared251; ++i) {
            auto s = slot(i);
            slots.push_back(cell(s.name, s.owner, s.next));
        }
        shared251 = 0;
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
    component_count = sum(len(ET.parse(program/part).getroot())
                          for part in ('services.rdb', 'services/services.rdb'))
    replace('        bytes.reserve(36864);', f'        components.reserve({component_count});')
    replace('        slots.reserve(2048);\n', '')
    section('    unsigned prefix(', '    OUString text(Name key)', '''    // The immutable dictionary and the mutable registry use one hash.
    // Only a full comparison can identify an entry in either table.
    static unsigned fold251(unsigned h) { return (h ^ (h >> 16)) & 1023; }
    static unsigned bucket(std::u16string_view value) {
        unsigned h = static_cast<unsigned>(value.size());
        for (char16_t c : value) h = 31*h + c;
        return fold251(h);
    }
    Name save(std::u16string_view value, unsigned b) {
        if (value.size() <= 255) {
            // Only intern the spelling. Even after detach, the immutable
            // chain can supply a key without publishing any unseen provider.
            const Index tail = installedTails251[b];
            for (Index i = tail; i;) {
                const auto& entry = installed251[i-1];
                if ((entry.next & 0x8000) && equal(entry.key, value)) {
                    asciiBytes += value.size();
                    return entry.key;
                }
                i = entry.next & 0x3fff;
                if (i == tail) break;
            }
        }
        if (std::all_of(value.begin(), value.end(), [](char16_t c) { return c < 128; }))
            asciiBytes += value.size();
        // Own arbitrary XML overrides before the parser advances.
        wide.emplace_back(value.data(), static_cast<sal_Int32>(value.size()));
        return sizeof(bytes) + wide.size()-1;
    }
''')
    replace('    Index heads[2048] = {};', '''    // Bootstrap links are one-based. Promote before publishing a link
    // that cannot fit in 16 bits. Failed allocations leave all links intact.
    struct Directory {
        std::vector<unsigned short> compact;
        std::vector<Index> large;
        Index get(unsigned b) const {
            if (!large.empty()) return large[b];
            return compact.empty() ? 0 : compact[b];
        }
        void prepare(Index next) {
            if (compact.empty()) compact.resize(1024);
            if (next > 65535 && large.empty())
                large.assign(compact.begin(), compact.end());
        }
        void set(unsigned b, Index next) {
            if (large.empty())
                compact[b] = static_cast<unsigned short>(next);
            else
                large[b] = next;
        }
    } tails;
    // A successful service lookup may reuse its slot while the row lives.
    // Never shortcut a named implementation, a dynamic provider or a miss.
    Index recent251[32] = {};''')
    section('    struct Row {', '    static constexpr unsigned char bytes', '''    struct Row {
        unsigned detail : 14;
        unsigned first : 12;
        Implementation::Form form : 2;
        bool single : 1;
        bool retired : 1;
        bool opened : 1;
        bool hasSingleton : 1;
    };
    static_assert(sizeof(Row) == 4);
    // Slot numbers only grow. Once the first slot overflows, keep full
    // coordinates for the remaining rows, indexed by their XML order.
    static constexpr unsigned wideFirst251 = 4095;
    struct WideRow { Index first, detail; };
    std::vector<WideRow> wideRows;
    // A compact row may first open after 16383 other implementations.
    // Allocate this exception table only for such late materializations.
    std::vector<Index> lateActive;
    Index wideIndex251(Index index) const {
        return index - (rows.size() - wideRows.size());
    }
    Index firstSlot(Index index) const {
        const auto first = rows[index].first;
        return first == wideFirst251 ? wideRows[wideIndex251(index)].first : first;
    }
    Index detail251(Row const& row) const {
        if (row.first != wideFirst251)
            return row.detail == 16383 ? lateActive[&row - rows.data()] : row.detail;
        return wideRows[wideIndex251(&row - rows.data())].detail;
    }
    void setDetail251(Row& row, Index value) {
        if (row.first == wideFirst251)
            wideRows[wideIndex251(&row - rows.data())].detail = value;
        else if (value >= 16383) {
            const Index i = &row - rows.data();
            if (i >= lateActive.size()) lateActive.resize(i+1);
            lateActive[i] = value;
            row.detail = 16383;
        } else {
            // Each compact row can own at most one literal. Installed
            // constructor offsets and odd literal keys both fit 14 bits.
            row.detail = value;
        }
    }
''' + (here/'service-origins251.inc').read_text()+'\n')
    section('    static unsigned bucket(OUString', '    Row* named(',
            (here/'service-chains251.inc').read_text())
    for method in ('bool equal(Name key, ', 'bool insert('):
        replace(method+'OUString const& name', method+'std::u16string_view name')
    replace('n+m != name.getLength()', 'static_cast<std::size_t>(n+m) != name.size()')
    replace('std::string_view symbol, bool single) {',
            'std::string_view symbol, bool single, Index deferred = 0, OUString const* file = nullptr) {')
    replace('rows.push_back({slots.size(), origin, 0, Implementation::Form::Explicit, single, false, false});',
            '''const Index pos = count251();
        const auto first = static_cast<unsigned>(std::min<Index>(pos, wideFirst251));
        if (first == wideFirst251 && wideRows.size() == wideRows.capacity())
            wideRows.reserve(wideRows.empty() ? 1 : wideRows.size()*2);
        const bool start = deferred ? deferred == components.size()+1
                                    : components.empty() || components.back().origin != origin;
        // Allocate before publishing a name. Rejected duplicates must never
        // extend a range or retain the rejected component.
        if (start && components.size() == components.capacity())
            components.reserve(components.empty() ? 1 : components.size()*2);
        // first is capped at the 12-bit escape above. GCC rejects its
        // runtime value in the aggregate initializer for the bit-field.
        Row entry251{};
        entry251.first = first;
        entry251.form = Implementation::Form::Explicit;
        entry251.single = single;
        rows.push_back(entry251);''')
    replace('        auto& row = rows.back();', '''        if (first == wideFirst251)
            wideRows.push_back({pos, 0});
        if (start)
            components.push_back({origin, rows.size(), deferred ? *file : OUString()});
        else
            components.back().end = rows.size();
        auto& row = rows.back();''')
    replace('row.detail = remember(name, symbol);', 'setDetail251(row, remember(name, symbol));')
    replace('restore(row.detail, id)', 'restore(detail251(row), id)')
    replace('row.detail = active.size();', 'setDetail251(row, active.size());')
    replace('++opened;\n        return active[row.detail];', '++opened;\n        return active.back();')
    replace('return active[row.detail];', 'return active[detail251(row)];')
    replace('std::move(id), row.origin,', 'std::move(id), originFor(index),')
    # The compact directory already owns the implementation name. Leave
    # namedImplementations for external registrations until full expansion.
    replace('        if (!data.namedImplementations.emplace(entry->name, entry).second)',
            '''        if (!data.namedImplementations.empty() &&
            data.namedImplementations.find(entry->name) != data.namedImplementations.end())''')
    replace('    ImplementationMap values;\n    for (std::size_t i = 0;',
            '''    auto named251 = namedImplementations;
    ImplementationMap values;
    for (std::size_t i = 0;''')
    replace('        for (auto const& name : impl->services)',
            '''        if (!named251.emplace(impl->name, impl).second)
            throw css::uno::RuntimeException(u"duplicate service record"_ustr);
        for (auto const& name : impl->services)''')
    replace('    services.swap(values);', '''    namedImplementations.swap(named251);
    services.swap(values);''')
    section('    bool retire(', '    // Zero means no explicit constructor.', '''
    template<class F> void visitActive251(F visit) const {
        for (auto const& entry : active)
            if (entry) visit(entry);
    }
    bool retire(OUString const& name, Entry* hold = nullptr, Data* owner = nullptr) {
        auto row = named(name);
        if (!row) return false;
        if (owner && row->hasSingleton) keep251(*owner, row-rows.data());
        if (row->opened) {
            auto& entry = active[detail251(*row)];
            if (hold) *hold = std::move(entry);
            else entry.reset();
        }
        row->retired = true;
        ++removed;
        return true;
    }
    template<class F> void retireOrigin251(OUString const& uri, F release, Data* owner = nullptr) {
        Index begin = 0;
        for (auto const& component : components) {
            if (component.file() == uri) {
                for (Index i = begin; i < component.end; ++i) {
                    auto& row = rows[i];
                    if (row.retired) continue;
                    if (owner && row.hasSingleton) keep251(*owner, i);
                    if (row.opened) {
                        auto& entry = active[detail251(row)];
                        release(entry);
                        entry.reset();
                    }
                    row.retired = true;
                    ++removed;
                }
            }
            begin = component.end;
        }
    }
''')
    replace('static_cast<unsigned long>(rows.capacity()*sizeof(Row)));',
            '''static_cast<unsigned long>(rows.capacity()*sizeof(Row)
                    + wideRows.capacity()*sizeof(WideRow) + lateActive.capacity()*sizeof(Index)));
            std::fprintf(stderr, "components251 %s %lu %lu\\n", phase,
                static_cast<unsigned long>(components.size()),
                static_cast<unsigned long>(components.capacity()*sizeof(Component)));
            std::fprintf(stderr, "links251 %s %lu %lu %lu %lu\\n", phase,
                static_cast<unsigned long>(shared251), static_cast<unsigned long>(count251()),
                static_cast<unsigned long>(slots.capacity()*sizeof(Cell)
                    + tails.compact.capacity()*sizeof(unsigned short)
                    + tails.large.capacity()*sizeof(Index) + extended.capacity()*sizeof(Slot)),
                static_cast<unsigned long>(sizeof(installed251)+sizeof(installedTails251)));''')
    replace('        auto id = text(slot(row.first).name);',
            '''        const Index begin = firstSlot(index);
        auto id = text(record251(begin).name);''')
    replace('std::move(symbol), row.single);', 'std::move(symbol), bool(row.single));')
    section('        for (Index i = row.first+1;', '        // The normal disposal walk',
            '''        // shallDispose() also checks singleton membership for
        // ordinary service requests. Publish it before returning the
        // owner and never mutate that list behind a live caller.
        if (row.hasSingleton)
            entry->singletons = namesFor251(index, begin, Singleton, entry);
''')
    replace('    Entry open(Data& data, Index index) {', '''    // Leave unused owners in the catalog and defer reverse service
    // names until enumeration. The singleton map itself stays lazy.
    Names namesFor251(Index index, Index begin, Kind kind, Entry const& entry) const {
        Names result;
        const Name idKey = record251(begin).name;
        for (Index i = begin+1; i < count251(); ++i) {
            const auto child = record251(i);
            if (child.row() != index)
                break;
            if (child.kind() == kind)
                result.push_back(child.name == idKey ? entry->name : text(child.name));
        }
        return result;
    }
    // Only content enumeration can publish an ImplementationWrapper.
    // Finish its list under the manager lock before returning a provider.
    // Full map expansion also needs the list. Neither path overwrites a
    // published list, even if another owner keeps a factory alive.
    Entry provider251(Data& data, Index index) {
        auto entry = open(data, index);
        if (entry->services.empty())
            entry->services = namesFor251(index, firstSlot(index), Service, entry);
        return entry;
    }
    Entry open(Data& data, Index index) {''')
    replace('catalog251->open(*this, i)', 'catalog251->provider251(*this, i)')
    replace('''for (Index i = heads[bucket(name)]; i; i = slot(i-1).next) {
            const Slot& s = slot(i-1);''',
            '''for (auto it = chain(tail251(bucket(name))); it.current;) {
            const Slot s = it.take();''')
    for before, after, count in (
            ('        order(true);\n', '', 3),
            ('for (Index i = heads[bucket(name)]; i;) {\n            auto s = slot(i-1);',
             'for (auto it = chain(tail251(bucket(name))); it.current;) {\n            auto s = it.take();', 2),
            ('            i = s.next;\n        }\n        if (auto it = data.services',
             '        }\n        if (auto it = data.services', 2)):
        if text.count(before) != count:
            raise ValueError('review catalog chain consumer '+before)
        text = text.replace(before, after)
    replace('        Index implementation = 0;', '''        const std::u16string_view query(name);
        const auto tag = query.empty() ? 0 :
            (query.size() ^ query.back() ^ (unsigned(query[query.size()/2]) << 1)) & 31;
        Index& saved = recent251[tag];
        if (saved) {
            const Slot prior = record251(saved-1);
            const auto& row = rows[prior.row()];
            if (!row.retired && equal(prior.name, query)) {
                ++hits;
                return active[detail251(row)];
            }
        }
        Index implementation = 0;''')
    replace('''            auto s = it.take();
            if (!rows[s.row()].retired && equal(s.name, name)) {
                if (s.kind() == Service)
                    return open(data, s.row());''', '''            const Index current = it.current;
            auto s = it.take();
            if (!rows[s.row()].retired && equal(s.name, name)) {
                if (s.kind() == Service) {
                    auto entry = open(data, s.row());
                    saved = current;
                    return entry;
                }''')
    for suffix in (';', ' == name;'):
        replace('if (key & 1)\n            return wide[key >> 1]'+suffix+'\n        Index at = key >> 1;',
                'if (key >= sizeof(bytes))\n            return wide[key-sizeof(bytes)]'+suffix+
                '\n        Index at = key;')
    # A mutable or explicitly expanded registry also needs all aliases.
    replace('The singleton map is already live after XML bootstrap.',
            'Defer the singleton map until mutation or expansion.')
    replace('    catalog251->trace(*this, "expand");',
            '    catalog251->mirror251(*this);\n    catalog251->trace(*this, "expand");')
    section('    void singletons(Data& data)', '    void keys(Data const& data, ImplementationMap& values) const {',
            (here/'service-context251.inc').read_text()+'''    void singletons(Data& data) {
        ImplementationMap values;
        for (Index i = 0; i < rows.size(); ++i) {
            if (!rows[i].hasSingleton || rows[i].retired)
                continue;
            auto entry = open(data, i);
            for (const auto& name : entry->singletons)
                values[name].push_back(entry);
        }
        detach251(data);
        data.singletons.swap(values);
        mirrored251 = true;
    }
''')
    # Provider enumerations can share the first exact key across all
    # remaining aliases without decoding or comparing the spelling again.
    replace('''    void enumerate(Data& data, OUString const& name, Providers& result) {
        for (auto it = chain(tail251(bucket(name))); it.current;) {
            auto s = it.take();
            if (s.kind() == Service && !rows[s.row()].retired && equal(s.name, name))
                result.push_back(open(data, s.row()));''',
            '''    void enumerate(Data& data, OUString const& name, Providers& result) {
        Name key = Index(-1);
        for (auto it = chain(tail251(bucket(name))); it.current;) {
            auto s = it.take();
            if (s.kind() != Service || rows[s.row()].retired)
                continue;
            if (key == Index(-1) ? equal(s.name, name) : key == s.name) {
                key = s.name;
                result.push_back(provider251(data, s.row()));
            }''')
    # getAvailableServiceNames requests names only. Walk the existing
    # ordered chains without building another map of empty provider lists.
    section('    void keys(Data const& data, ImplementationMap& values)',
            '    void trace(Data const& data,', '''    Index keys(Data const& data, OUString* emit) const {
        if (!emit && !removed && data.services.empty())
            return serviceNames251;
        Index count = 0;
        for (unsigned group = 0; group < 1024; ++group) {
            const auto start = chain(tail251(group));
            for (auto it = start; it.current;) {
                const auto current = it.current;
                auto s = it.take();
                if (s.kind() != Service || rows[s.row()].retired)
                    continue;
                // Interned names are exact even for custom UTF-16 keys.
                // First live provider wins, regardless of retired aliases.
                bool seen = false;
                for (auto prior = start; prior.current != current;) {
                    auto p = prior.take();
                    if (p.kind() == Service && p.name == s.name && !rows[p.row()].retired) {
                        seen = true;
                        break;
                    }
                }
                if (!seen) {
                    if (emit) emit[count] = text(s.name);
                    ++count;
                }
            }
        }
        for (auto const& item : data.services) {
            bool seen = false;
            for (auto it = chain(tail251(bucket(item.first))); it.current;) {
                auto s = it.take();
                if (s.kind() == Service && !rows[s.row()].retired && equal(s.name, item.first)) {
                    seen = true;
                    break;
                }
            }
            if (!seen) {
                if (emit) emit[count] = item.first;
                ++count;
            }
        }
        return count;
    }
''')
    # The caller still classifies every live XML entry. The low bit selects
    # exact owned overrides. Even keys point to the complete spelling
    # recipe, including both the normalized tail and the factory suffix.
    replace('    std::vector<unsigned char> constructors;\n', '')
    replace('        constructors.reserve(6144);\n', '')
    section('        if (prefix.size() > 255 || constructors.size()', '    OString restore(',
            '''        if (prefix.size() <= 255) {
            const unsigned tail = n | (suffix ? 128 : 0);
            const unsigned hash = prefix.empty() ? 0 :
                (prefix.size() ^ static_cast<unsigned char>(prefix.back()) ^
                 (static_cast<unsigned char>(prefix.front()) << 1)) & 127;
            const unsigned tag = (hash ^ tail) & 127;
            for (Index at = factoryStarts[tag]; at < factoryStarts[tag+1];
                 at += 2 + factoryBytes[at]) {
                if (prefix.size() == factoryBytes[at] && tail == factoryBytes[at+1] &&
                    prefix == std::string_view(reinterpret_cast<const char*>(
                        factoryBytes + at + 2), prefix.size()))
                    return (at+1) << 1;
            }
        }
        // A custom spelling may contain arbitrary bytes or exceed the
        // packaged length bound. Own the original, including embedded NULs.
        literals.emplace_back(symbol.data(), static_cast<sal_Int32>(symbol.size()));
        return ((literals.size()-1) << 1) | 1;
    }
''')
    replace('auto p = constructors.data() + ((key >> 1)-1);',
            'auto p = factoryBytes + ((key >> 1)-1);')
    replace('static_cast<unsigned long>(constructors.size()),',
            'static_cast<unsigned long>(sizeof(factoryBytes) + sizeof(factoryStarts)),')
    replace('static_cast<unsigned long>(constructors.capacity()),', '0ul,')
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

    replace('    OUString attrLoader_;', '    Catalog::Index deferred251_ = 0;\n    OUString attrLoader_;')
    replace('    attrLoader_ = OUString();', '    deferred251_ = 0;\n    attrLoader_ = OUString();')
    replace('if (!attrUri_.isEmpty())', 'if (deferred251_ || !attrUri_.isEmpty())')
    replace('''            attrUri_ = reader_.getAttributeValue(false).convertFromUtf8();
            if (attrUri_.isEmpty())''', '''            auto value = reader_.getAttributeValue(false);
            if (data_->catalog251 && !alienContext_.is() && !reader_.getUrl().isEmpty() && value.length>0)
                deferred251_ = data_->catalog251->candidate251(
                    {value.begin, static_cast<std::size_t>(value.length)});
            if (deferred251_) continue;
            attrUri_ = value.convertFromUtf8();
            if (attrUri_.isEmpty())''')
    replace('\n    if (attrUri_.isEmpty()) {', '''\n    if (deferred251_) {
        if (attrLoader_ == u"com.sun.star.loader.SharedLibrary" && attrEnvironment_ == u"gcc3"
            && attrPrefix_.isEmpty()) {
            origin_.clear();
            return;
        }
        attrUri_ = Catalog::address251(deferred251_-1);
        deferred251_ = 0;
    }
    if (attrUri_.isEmpty()) {''')
    replace('if (origin_->environment.isEmpty())','if (!deferred251_ && origin_->environment.isEmpty())')
    name = (here/'service-attribute251.inc').read_text()
    replace('class Parser {', name+'\nclass Parser {')
    replace('    OUString currentName251_;\n', '')
    replace('    OUString getNameAttribute();',
            '    using Catalog = cppuhelper::ServiceManager::Data::Catalog251;\n'
            '    void getNameAttribute(RegistrationName251& attribute, Catalog::Kind kind);')
    replace('    OUString attrName;\n    OString attrConstructor;',
            '    RegistrationName251 attribute;\n    OString attrConstructor;')
    replace('attrName = reader_.getAttributeValue(false).convertFromUtf8();',
            'attribute.read(reader_.getAttributeValue(false), bool(data_->catalog251));')
    replace('    currentName251_ = attrName;\n', '')
    replace('catalog251->insert(attrName, origin_, symbol, attrSingleInstance)',
            'catalog251->insert(attribute.view(), origin_, symbol, attrSingleInstance, deferred251_, &reader_.getUrl())')
    replace('    } else {\n        implementation_ =\n',
            '    } else {\n        auto const& attrName = attribute.owned;\n        implementation_ =\n')
    replace('+ attrName\n', '+ OUString(attribute.view())\n')
    for kind in ('Service', 'Singleton'):
        replace(f'''    OUString name(getNameAttribute());
    if (data_->catalog251) {{
        data_->catalog251->append(name, cppuhelper::ServiceManager::Data::Catalog251::{kind});
        return;
    }}''', f'''    RegistrationName251 attribute;
    getNameAttribute(attribute, Catalog::{kind});
    if (data_->catalog251) return;
    auto const& name = attribute.owned;''')
    replace('OUString Parser::getNameAttribute() {\n    OUString attrName;',
            '''void Parser::getNameAttribute(RegistrationName251& attribute, Catalog::Kind kind) {
    sal_Int32 matched = 0;''')
    start = text.index('        auto const& id = currentName251_;')
    end = text.index('        if (attrName.isEmpty())', start)
    replace(text[start:end], '''        if (data_->catalog251 && data_->catalog251->matchesAlias251(kind, bytes.begin, bytes.length)) {
            matched = bytes.length;
            continue;
        }
        attribute.read(bytes, bool(data_->catalog251));
''')
    replace('    return attrName;\n}', '''    if (matched)
        data_->catalog251->publish251(kind, matched);
    else if (data_->catalog251)
        data_->catalog251->append(attribute.view(), kind);
}''')
    start = text.index('void Parser::getNameAttribute(')
    end = text.index('    if (matched)',start)
    part = text[start:end]
    if part.count('attrName.isEmpty()') != 3:
        raise ValueError('review alias name validation')
    replace(part, part.replace('!attrName.isEmpty()', 'matched || !attribute.empty()')
                      .replace('attrName.isEmpty()', '!matched && attribute.empty()'))
    if text.count('attrName.isEmpty()') != 3:
        raise ValueError('review parser name validation')
    return text.replace('attrName.isEmpty()', 'attribute.empty()')


def active_owners(text):
    def replace(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ValueError('review service lifetime '+old[:60])
        text = text.replace(old, new)

    # A new consumer could depend on the list before enumeration.
    before = text.index('class ContentEnumeration:')
    manager = text[before:]
    if (manager.count('new ImplementationWrapper(') != 2 or
            manager.count('impl->services') != 5 or
            manager.count('data_.catalog251->enumerate(data_, aServiceName, impls);') != 1):
        raise ValueError('review service name consumers')
    # Collect under the same locks as the ordinary named map. The manager
    # still swaps all ownership to clear before releasing the lock.
    start = text.index('        for (const auto& rEntry : data_.namedImplementations)')
    end = text.index('        for (const auto& rEntry : data_.dynamicImplementations)', start)
    old = text[start:end]
    body = old[old.index('            assert(rEntry.second);'):].removesuffix('        }\n')
    if (not old.endswith('        }\n') or old.count('rEntry.second') != 6
            or 'rEntry.second->runtime->disposeInstance' not in body):
        raise ValueError('review service disposal')
    replace(old, '''        auto collect251 = [&](auto const& entry251) {
''' + body.replace('rEntry.second', 'entry251') + '''        };
        if (data_.catalog251)
            data_.catalog251->visitActive251(collect251);
        for (const auto& rEntry : data_.namedImplementations)
            collect251(rEntry.second);
''')
    # Retain removed objects until the caller has released the manager
    # lock. Only singleton aliases are mirrored in the mutable maps.
    replace('                data_.catalog251->retireUnused(rUri);',
            '''                data_.catalog251->retireOrigin251(rUri, [&](auto const& entry251) {
                    clear.push_back(entry251);
                    if (data_.catalog251->mirrored251)
                        removeFromImplementationMap(
                            &data_.singletons, entry251->singletons, entry251);
                }, &data_);''')
    replace('''                    if (!data_.catalog251 || !data_.catalog251->retire(j->first))
                        removeFromImplementationMap(
                            &data_.services, j->second->services, j->second);''',
            '''                    removeFromImplementationMap(
                        &data_.services, j->second->services, j->second);''')
    replace('        bool indexed251 = data_.catalog251 && data_.catalog251->retire(name);',
            '''        if (data_.catalog251 && data_.catalog251->retire(name, &clear, &data_)) {
            if (clear && data_.catalog251->mirrored251)
                removeFromImplementationMap(&data_.singletons, clear->singletons, clear);
            return;
        }''')
    replace('            if (indexed251)\n                return;\n', '')
    replace('''        if (!indexed251)
            removeFromImplementationMap(
                &data_.services, i->second->services, i->second);''',
            '''        removeFromImplementationMap(
            &data_.services, i->second->services, i->second);''')
    return text


def context_factories(text):
    def replace(a, b):
        nonlocal text
        if text.count(a) != 1:
            raise ValueError('review singleton lifetime '+a[:60])
        text = text.replace(a, b)

    # The legacy registry branch still requires all maps. XML only needs
    # context keys. Mirror before a mutation can replace the selected row.
    replace('        data_.catalog251->singletons(data_);\n        data_.catalog251->trace(data_, "init");',
            '        data_.catalog251->trace(data_, "init");')
    marker = '        data_.namedImplementations.insert('
    replace(marker, '''        if (data_.catalog251 && !extra.singletons.empty())
            data_.catalog251->mirror251(data_);
'''+marker)
    replace('        data_.catalog251.swap(clear.catalog251);',
            '''        if (data_.catalog251) data_.catalog251->detach251(data_);
        data_.catalog251.swap(clear.catalog251);''')
    marker = '    SingletonFactory(const SingletonFactory&) = delete;'
    replace(marker, '''    using Data = cppuhelper::ServiceManager::Data;
    SingletonFactory(rtl::Reference<cppuhelper::ServiceManager> const& manager,
                     Data& data, std::mutex& mutex, Data::Catalog251::Pending251 const& pending):
        manager_(manager), data_(&data), mutex_(&mutex), pending_(pending) {}

'''+marker)
    marker = '        implementation_;\n};\n\ncss::uno::Reference< css::uno::XInterface >\nSingletonFactory::'
    replace(marker, '''        implementation_;
    // manager_ owns both objects. Only metadata is resolved under its
    // lock. Loading, constructors and UNO callbacks run after unlock.
    Data* data_ = nullptr;
    std::mutex* mutex_ = nullptr;
    Data::Catalog251::Pending251 pending_;
    std::shared_ptr<Data::Implementation> selected251() const {
        if (!pending_) return implementation_;
        std::unique_lock guard(*mutex_);
        return pending_->resolve(*data_);
    }
};

css::uno::Reference< css::uno::XInterface >
SingletonFactory::''')
    for method in ('createInstance(', 'createInstanceWithArguments('):
        replace('    manager_->loadImplementation(Context, implementation_);\n    return implementation_->'+method,
                '    auto selected = selected251();\n    manager_->loadImplementation(Context, selected);\n    return selected->'+method)
    marker = '    for (const auto& [rName, rImpls] : data_.singletons)'
    replace(marker, '''    if (data_.catalog251 && !data_.catalog251->mirrored251) {
        data_.catalog251->contexts251([&](OUString const& name, auto const& ticket) {
            entries->push_back(cppu::ContextEntry_Init(
                "/singletons/" + name,
                css::uno::Any(css::uno::Reference<css::lang::XSingleComponentFactory>(
                    new SingletonFactory(this, data_, m_aMutex, ticket))), true));
        });
        return;
    }
'''+marker)
    return text


def activity(text):
    """Observe direct requests, singleton factories and enumeration wrappers."""
    marker = 'cppuhelper::ServiceManager::Data::Implementation::'
    def once(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ValueError('review UNO service activity boundary ' + old)
        text = text.replace(old, new)

    for suffix, kind in [('', 'plain'), ('WithArguments', 'args')]:
        start = text.index(marker+'createInstance'+suffix+'(')
        stop = text.index('\n}', start)
        body = text[start:stop]
        single = '            runtime->singleInstance = doCreateInstance'+suffix+'('
        ordinary = '        inst = doCreateInstance'+suffix+'('
        result = '    updateDisposeInstance(singletonRequest, inst);'
        reuse = '        }\n        inst = runtime->singleInstance;'
        if any(body.count(x)!=1 for x in (single,ordinary,result,reuse)):
            raise ValueError('review implementation construction branches')
        call = 'serviceActivity251("'+kind+'", &name);\n'
        once(body,body.replace(single, '            '+call+single)
             .replace(ordinary, '        '+call+ordinary)
             .replace(reuse, '        } else {\n            serviceActivity251("reuse", &name);\n'+reuse)
             .replace(result, result+'\n    serviceActivity251(inst.is() ? "returned" : "empty", &name);'))
    end = '            data_.catalog251->trace(data_, "dispose");'
    once(end, end+'\n        serviceActivity251("end");')
    include = '#include "servicemanager.hxx"'
    once(include, include+'\n'+(here/'service-activity251.inc').read_text())
    return text


def generate(program, source, target):
    text = source.read_text()
    original = (here.parent/'service-catalog.inc').read_text()
    if text.count(original) != 1:
        raise ValueError('review original service manager')
    # The manager lock spans counting and copying. Neither pass opens
    # components or invokes callbacks. Keep the original size exception.
    old = '''    Data::ImplementationMap keys251;
    if (data_.catalog251)
        data_.catalog251->keys(data_, keys251);
    auto const& available251 = data_.catalog251 ? keys251 : data_.services;
    if (available251.size() > o3tl::make_unsigned(SAL_MAX_INT32)) {'''
    result = '    return comphelper::mapKeysToSequence(available251);'
    if text.count(old) != 1 or text.count(result) != 1:
        raise ValueError('review service enumeration lock and result')
    text = text.replace(old, '''    const auto count251 = data_.catalog251
        ? data_.catalog251->keys(data_, nullptr) : data_.services.size();
    if (count251 > o3tl::make_unsigned(SAL_MAX_INT32)) {''').replace(result, '''    if (!data_.catalog251)
        return comphelper::mapKeysToSequence(data_.services);
    css::uno::Sequence<OUString> names251(static_cast<sal_Int32>(count251));
    if (count251) {
        auto written = data_.catalog251->keys(data_, names251.getArray());
        assert(written == count251);
        (void)written;
    }
    return names251;''')
    provider = '''
cppuhelper::ServiceManager::Data::Implementation::Origin
cppuhelper::ServiceManager::Data::Catalog251::registration251(Index i, OUString const& file) {
    return new Implementation::Registration(u"com.sun.star.loader.SharedLibrary"_ustr,
        address251(i), u"gcc3"_ustr, OUString(), {}, file);
}
'''
    text = parser(context_factories(active_owners(text)).replace(original, catalog(program)+provider))
    bootstrap = runpy.run_path(str(here/'service-bootstrap251.py'))
    trace = here.parent.parent/'trace-services251'
    if trace.is_file():
        if trace.read_text()!='diagnostic-only\n' or here.parent.name!='current':
            raise ValueError('unexpected service trace configuration')
        text = activity(text)
    target.write_text(bootstrap['apply'](text,program,factory_prefixes(program,recipes=True),origins(program)[1]))


def verify(program, *, check_peers=False):
    """Check the service and factory tables in the final SPARC image against the shipped XML."""
    import struct
    helper = (program/'libuno_cppuhelpergcc3.so.3').read_bytes()
    data, offsets, _ = dictionary(program)
    factory, factory_starts = factory_prefixes(program)
    cells, directory = registration_cells(program)
    packed = b''.join(struct.pack('>HHH', *cell) for cell in cells)
    if helper.count(packed) != 1 or helper.count(struct.pack('>1024H', *directory)) != 1:
        raise ValueError('installed service records differ from staged XML')
    libs,locations,boundary = origins(program)
    if check_peers:
        bootstrap = runpy.run_path(str(here/'service-bootstrap251.py'))
        recipes,_,_ = bootstrap['encode'](program,factory_prefixes(program,recipes=True),locations)
        if helper.count(struct.pack('>'+str(len(recipes))+'H',*recipes)) != 1:
            raise ValueError('installed bootstrap recipes differ from staged XML')
        peers = origin_peers(libs,locations,boundary)
        fmt = 'B' if len(peers)<=256 else 'H'
        if helper.count(struct.pack('>'+str(len(peers))+fmt,*peers)) != 1:
            raise ValueError('installed library registration links differ from staged XML')
    for section in (data, factory, libs, struct.pack('>'+str(len(locations))+'H',*locations), *(struct.pack('>'+str(len(w))+'H', *w) for w in (offsets, factory_starts))):
        if helper.count(section) != 1:
            raise ValueError('review installed service name bank')
    print(len(data), 'service name bytes,', len(offsets)-1, 'shared prefixes')
