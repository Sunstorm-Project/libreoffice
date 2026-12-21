// XML still passes the normal registry parser. Own the decoded names in a
// compact index until a service, implementation or singleton is requested.
// Only bootstrap writes without the manager lock. No entry holds XML spans.
struct cppuhelper::ServiceManager::Data::Catalog251 {
    using Entry = std::shared_ptr<Implementation>;
    using Index = std::size_t;
    enum Kind { Named, Service, Singleton };

    // A row consumes more than four bytes, so its vector index leaves
    // two bits for the registration kind even on 32-bit Solaris.
    using Name = Index;
    struct Slot {
        Name name;
        Index owner;
        Index next;
        Index row() const { return owner >> 2; }
        Kind kind() const { return static_cast<Kind>(owner & 3); }
    };
    // A bootstrap slot normally needs just two 16-bit links. Kind 3 is
    // reserved for registrations beyond either bound. Preserve full offsets
    // for those rows, without limiting the size of an extension registry.
    struct Cell { Index key; Index links; };
    std::vector<Slot> extended;
    Slot slot(Index i) const {
        const auto c = slots[i];
        return c.links == 3 ? extended[c.key] : Slot{c.key, c.links & 65535, c.links >> 16};
    }
    Cell cell(Name key, Index owner, Index next) {
        if (owner <= 65535 && next <= 65535)
            return {key, owner | (next << 16)};
        extended.push_back({key, owner, next});
        return {extended.size()-1, 3};
    }
    // Until first use, detail locates the constructor. Afterwards it is an
    // index into the active entries. No pointer into either vector escapes.

    struct Row {
        Index first;
        Implementation::Origin origin;
        Index detail;
        Implementation::Form form;
        bool single;
        bool retired;
        bool opened;
    };

    // A prefix is the part through the last dot, including the dot.
    // IDs 1..255 are dictionary references, zero denotes a literal.
    // Offsets survive vector growth. All comparisons use exact bytes.
    std::vector<unsigned char> bytes;
    Index prefixes[256] = {};
    Index asciiBytes = 0;
    Index prefixCount = 0;
    std::vector<OUString> wide;
    std::vector<Row> rows;
    std::vector<Cell> slots;
    std::vector<unsigned char> constructors;
    std::vector<OString> literals;
    std::vector<Entry> active;
    Index heads[2048] = {};
    Index hits = 0;
    Index opened = 0;
    Index removed = 0;

    Catalog251() {
        // The staged registries contain 871 implementations. Avoid retaining
        // several old copies during vector growth on the Solaris allocator.
        rows.reserve(896);
        slots.reserve(2048);
        bytes.reserve(36864);
        constructors.reserve(6144);
    }
    unsigned prefix(OUString const& value, sal_Int32 length, unsigned hash) {
        if (length < 5)
            return 0;
        // Bound registration work even for inputs with many rare prefixes.
        // An unshared prefix is part of the literal suffix.
        for (unsigned j = 0; j < 32; ++j) {
            const unsigned id = (hash + j) & 255;
            if (!id)
                continue;
            Index& entry = prefixes[id];
            if (!entry) {
                const Index at = bytes.size();
                bytes.push_back(static_cast<unsigned char>(length));
                for (sal_Int32 i = 0; i < length; ++i)
                    bytes.push_back(static_cast<unsigned char>(value[i]));
                entry = at + 1;
                ++prefixCount;
                return id;
            }
            if (bytes[entry-1] != length)
                continue;
            sal_Int32 i = 0;
            while (i < length && bytes[entry+i] == value[i])
                ++i;
            if (i == length)
                return id;
        }
        return 0;
    }
    Name save(OUString const& value) {
        sal_Int32 length = value.getLength();
        sal_Int32 cut = 0;
        unsigned h = 0, before = 0;
        for (sal_Int32 i = 0; i < length; ++i) {
            auto c = value[i];
            if (c >= 128) {
                wide.push_back(value);
                return ((wide.size()-1) << 1) | 1;
            }
            h = 31 * h + c;
            if (c == '.') {
                cut = i + 1;
                before = h;
            }
        }
        asciiBytes += length;
        // Long names and non-ASCII registrations own their full OUString.
        // The low bit selects that storage, independently of the dictionary.
        if (length > 255 || bytes.size() > (Index(-1) >> 1) - 512) {
            wide.push_back(value);
            return ((wide.size()-1) << 1) | 1;
        }
        unsigned id = prefix(value, cut, before ^ (before >> 8));
        if (!id)
            cut = 0;
        const Index start = bytes.size();
        bytes.push_back(static_cast<unsigned char>(id));
        bytes.push_back(static_cast<unsigned char>(length - cut));
        for (sal_Int32 i = cut; i < length; ++i)
            bytes.push_back(static_cast<unsigned char>(value[i]));
        return start << 1;
    }
    OUString text(Name key) const {
        if (key & 1)
            return wide[key >> 1];
        Index at = key >> 1;
        Index base = prefixes[bytes[at]];
        sal_Int32 n = base ? bytes[base-1] : 0;
        sal_Int32 m = bytes[at+1];
        char decoded[256];
        for (sal_Int32 i = 0; i < n; ++i)
            decoded[i] = static_cast<char>(bytes[base+i]);
        for (sal_Int32 i = 0; i < m; ++i)
            decoded[n+i] = static_cast<char>(bytes[at+2+i]);
        return OUString(decoded, n+m, RTL_TEXTENCODING_ASCII_US);
    }
    bool equal(Name key, OUString const& name) const {
        if (key & 1)
            return wide[key >> 1] == name;
        Index at = key >> 1;
        Index base = prefixes[bytes[at]];
        sal_Int32 n = base ? bytes[base-1] : 0;
        sal_Int32 m = bytes[at+1];
        if (n+m != name.getLength())
            return false;
        for (sal_Int32 i = 0; i < m; ++i)
            if (bytes[at+2+i] != name[n+i])
                return false;
        for (sal_Int32 i = 0; i < n; ++i)
            if (bytes[base+i] != name[i])
                return false;
        return true;
    }
    static unsigned bucket(OUString const& name) {
        return static_cast<unsigned>(name.hashCode()) & 2047;
    }
    // Prepend during XML registration so a succession of providers for
    // one service can immediately reuse the latest spelling. Reverse each
    // chain once for lookup. Later dynamic additions use the mutable maps.
    bool ordered = false;
    void order(bool forward) {
        if (ordered == forward)
            return;
        // Each large next-index occurs at most once. Allocate before
        // changing any chain so an allocation failure leaves it intact.
        if (slots.size() > 65535)
            extended.reserve(extended.size() + slots.size() - 65535);
        for (auto& head : heads) {
            Index previous = 0;
            while (head) {
                auto& item = slots[head-1];
                auto next = slot(head-1).next;
                if (item.links == 3)
                    extended[item.key].next = previous;
                else
                    item = cell(item.key, item.links & 65535, previous);
                previous = head;
                head = next;
            }
            head = previous;
        }
        ordered = forward;
    }
    bool append(OUString const& name, Kind kind) {
        order(false);
        Index& head = heads[bucket(name)];
        Name key = Index(-1);
        for (Index i = head; i;) {
            auto s = slot(i-1);
            if (equal(s.name, name)) {
                if (kind == Named && s.kind() == Named && !rows[s.row()].retired)
                    return false;
                key = s.name;
                if (kind != Named)
                    break;
            }
            i = s.next;
        }
        slots.push_back(cell(key == Index(-1) ? save(name) : key,
                             ((rows.size()-1) << 2) | Index(kind), head));
        head = slots.size();
        return true;
    }
    Row* named(OUString const& name) {
        for (Index i = heads[bucket(name)]; i; i = slot(i-1).next) {
            const Slot& s = slot(i-1);
            if (s.kind() == Named && !rows[s.row()].retired && equal(s.name, name))
                return &rows[s.row()];
        }
        return nullptr;
    }
    bool retire(OUString const& name) {
        Row* row = named(name);
        if (!row)
            return false;
        row->retired = true;
        if (row->opened)
            active[row->detail].reset();
        ++removed;
        return true;
    }
    void retireUnused(OUString const& uri) {
        for (auto& row : rows) {
            if (!row.opened && !row.retired && row.origin->rdbFile == uri) {
                row.retired = true;
                ++removed;
            }
        }
    }
    // Zero means no explicit constructor. Even nonzero keys refer to a
    // length-prefixed literal followed by a tail shared with the normalized
    // implementation name and the optional standard factory suffix. Odd
    // keys own arbitrary long symbols. No byte is a terminator in the index.
    static constexpr std::string_view suffix251 = "_get_implementation";
    static char normalized251(char16_t c) {
        return c == u'.' ? '_' : static_cast<char>(c);
    }
    Index remember(std::u16string_view name, std::string_view symbol) {
        if (symbol.empty())
            return 0;
        std::string_view prefix(symbol);
        const bool suffix = prefix.ends_with(suffix251);
        if (suffix)
            prefix.remove_suffix(suffix251.size());
        Index n = 0;
        while (n < 127 && n < prefix.size() && n < name.size()) {
            const auto c = name[name.size()-1-n];
            if (c >= 128 || normalized251(c) != prefix[prefix.size()-1-n])
                break;
            ++n;
        }
        prefix.remove_suffix(n);
        if (prefix.size() > 255 || constructors.size() >= (Index(-1) >> 1)) {
            literals.emplace_back(symbol.data(), static_cast<sal_Int32>(symbol.size()));
            return ((literals.size()-1) << 1) | 1;
        }
        const Index key = (constructors.size()+1) << 1;
        constructors.push_back(static_cast<unsigned char>(prefix.size()));
        constructors.push_back(static_cast<unsigned char>(n | (suffix ? 128 : 0)));
        constructors.insert(constructors.end(), prefix.begin(), prefix.end());
        return key;
    }
    OString restore(Index key, std::u16string_view name) const {
        if (!key)
            return {};
        if (key & 1)
            return literals[key >> 1];
        auto p = constructors.data() + ((key >> 1)-1);
        const auto n = p[1] & 127u;
        char value[255+127+suffix251.size()];
        sal_Int32 length = 0;
        for (unsigned i = 0; i < p[0]; ++i)
            value[length++] = static_cast<char>(p[2+i]);
        for (auto c : name.substr(name.size()-n))
            value[length++] = normalized251(c);
        if (p[1] & 128)
            for (auto c : suffix251)
                value[length++] = c;
        return OString(value, length);
    }
    bool insert(OUString const& name, Implementation::Origin const& origin,
                std::string_view symbol, bool single) {
        rows.push_back({slots.size(), origin, 0, Implementation::Form::Explicit, single, false, false});
        if (!append(name, Named)) {
            rows.pop_back();
            return false;
        }
        auto& row = rows.back();
        row.form = Implementation::classify(name, symbol);
        if (row.form == Implementation::Form::Explicit)
            row.detail = remember(name, symbol);
        return true;
    }
    Entry open(Data& data, Index index) {
        auto& row = rows[index];
        assert(!row.retired);
        if (row.opened) {
            ++hits;
            return active[row.detail];
        }
        auto id = text(slot(row.first).name);
        auto symbol = restore(row.detail, id);
        auto entry = std::make_shared<Implementation>(
            std::move(id), row.origin, std::move(symbol), row.single);
        entry->form = row.form;
        for (Index i = row.first+1; i < slots.size(); ++i) {
            const auto child = slot(i);
            if (child.row() != index)
                break;
            auto& names = child.kind() == Singleton ? entry->singletons : entry->services;
            names.push_back(equal(child.name, entry->name)
                            ? entry->name : text(child.name));
        }
        // The normal disposal walk sees every materialized instance, even
        // those reached only via an implementation name or enumeration.
        // Reserve before publishing. A failed allocation or duplicate
        // leaves the original constructor available for another attempt.
        if (active.size() == active.capacity())
            active.reserve(active.empty() ? 128 : active.size()*2);
        if (!data.namedImplementations.emplace(entry->name, entry).second)
            throw css::uno::RuntimeException(u"duplicate service record"_ustr);
        row.detail = active.size();
        active.push_back(std::move(entry));
        row.opened = true;
        ++opened;
        return active[row.detail];
    }
    Entry first(Data& data, OUString const& name) {
        order(true);
        // A service outranks an implementation of the same name, including
        // a service added through the mutable registration API.
        Index implementation = 0;
        for (Index i = heads[bucket(name)]; i;) {
            auto s = slot(i-1);
            if (!rows[s.row()].retired && equal(s.name, name)) {
                if (s.kind() == Service)
                    return open(data, s.row());
                if (s.kind() == Named)
                    implementation = s.row()+1;
            }
            i = s.next;
        }
        if (auto it = data.services.find(name); it != data.services.end())
            return it->second[0];
        if (implementation)
            return open(data, implementation-1);
        auto it = data.namedImplementations.find(name);
        return it == data.namedImplementations.end() ? Entry() : it->second;
    }
    void enumerate(Data& data, OUString const& name, Providers& result) {
        order(true);
        for (Index i = heads[bucket(name)]; i;) {
            auto s = slot(i-1);
            if (s.kind() == Service && !rows[s.row()].retired && equal(s.name, name))
                result.push_back(open(data, s.row()));
            i = s.next;
        }
        if (auto it = data.services.find(name); it != data.services.end())
            result.append(it->second.begin(), it->second.end());
    }
    void singletons(Data& data) {
        order(true);
        ImplementationMap values;
        for (Index i = 0; i < slots.size(); ++i)
            if (auto s = slot(i); s.kind() == Singleton && !rows[s.row()].retired)
                values[text(s.name)].push_back(open(data, s.row()));
        data.singletons.swap(values);
    }
    void keys(Data const& data, ImplementationMap& values) const {
        for (Index i = 0; i < slots.size(); ++i)
            if (auto s = slot(i); s.kind() == Service && !rows[s.row()].retired)
                values.try_emplace(text(s.name));
        for (auto const& item : data.services)
            values.try_emplace(item.first);
    }
    void trace(Data const& data, char const* phase) const {
        if (std::getenv("SST251_UI_TRACE")) {
            std::fprintf(stderr, "storage251 %s %lu %lu %lu %lu %lu %lu\n", phase,
                static_cast<unsigned long>(bytes.size()),
                static_cast<unsigned long>(prefixCount),
                static_cast<unsigned long>(wide.size()),
                static_cast<unsigned long>(bytes.capacity()),
                static_cast<unsigned long>(slots.capacity()*sizeof(Cell)),
                static_cast<unsigned long>(rows.capacity()*sizeof(Row)));
            std::fprintf(stderr, "factory251 %s %lu %lu %lu %lu %lu %lu\n", phase,
                static_cast<unsigned long>(constructors.size()),
                static_cast<unsigned long>(constructors.capacity()),
                static_cast<unsigned long>(literals.size()),
                static_cast<unsigned long>(extended.size()),
                static_cast<unsigned long>(active.size()),
                static_cast<unsigned long>(active.capacity()*sizeof(Entry)));
            std::fprintf(stderr, "catalog251 %s %lu %lu %lu %lu %lu %lu\n", phase,
                static_cast<unsigned long>(rows.size()),
                static_cast<unsigned long>(opened),
                static_cast<unsigned long>(hits),
                static_cast<unsigned long>(asciiBytes),
                static_cast<unsigned long>(data.services.size()),
                static_cast<unsigned long>(removed));
        }
    }
};

// A legacy binary registry during bootstrap or an explicit preload requires
// complete maps. Dynamic insertions use the existing mutable maps alongside
// the index. The singleton map is already live after XML bootstrap.
void cppuhelper::ServiceManager::Data::expand251() {
    if (!catalog251)
        return;
    catalog251->trace(*this, "expand");
    ImplementationMap values;
    for (std::size_t i = 0; i < catalog251->rows.size(); ++i) {
        if (catalog251->rows[i].retired)
            continue;
        auto const& impl = catalog251->open(*this, i);
        for (auto const& name : impl->services)
            values[name].push_back(impl);
    }
    for (auto const& item : services)
        values[item.first].append(item.second.begin(), item.second.end());
    services.swap(values);
    catalog251.reset();
}
