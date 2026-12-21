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
    static_assert(sizeof(Slot) == 3 * sizeof(Index));
    struct Row {
        Index first;
        Implementation::Origin origin;
        OString symbol;
        Implementation::Form form;
        bool single;
        bool retired;
        Entry cached;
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
    std::vector<Slot> slots;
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
    void append(OUString const& name, Kind kind) {
        Index& head = heads[bucket(name)];
        // Reuse spelling only. Distinct providers, aliases and duplicate
        // registrations still have separate slots in their original order.
        Index same = head;
        while (same && !equal(slots[same-1].name, name))
            same = slots[same-1].next;
        const Name key = same ? slots[same-1].name : save(name);
        slots.push_back({key, ((rows.size()-1) << 2) | Index(kind), head});
        head = slots.size();
    }
    Row* named(OUString const& name) {
        for (Index i = heads[bucket(name)]; i; i = slots[i-1].next) {
            const Slot& s = slots[i-1];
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
        row->cached.reset();
        ++removed;
        return true;
    }
    void retireUnused(OUString const& uri) {
        for (auto& row : rows) {
            if (!row.cached && !row.retired && row.origin->rdbFile == uri) {
                row.retired = true;
                ++removed;
            }
        }
    }
    bool insert(OUString const& name, Implementation::Origin const& origin,
                OString symbol, bool single) {
        if (named(name))
            return false;
        const auto form = Implementation::classify(name, symbol);
        if (form != Implementation::Form::Explicit)
            symbol.clear();
        rows.push_back({slots.size(), origin, std::move(symbol), form, single, false, {}});
        append(name, Named);
        return true;
    }
    Entry const& open(Data& data, Index index) {
        auto& row = rows[index];
        assert(!row.retired);
        if (row.cached) {
            ++hits;
            return row.cached;
        }
        auto entry = std::make_shared<Implementation>(
            text(slots[row.first].name), row.origin, row.symbol, row.single);
        entry->form = row.form;
        for (Index i = row.first+1; i < slots.size() && slots[i].row() == index; ++i) {
            auto& names = slots[i].kind() == Singleton ? entry->singletons : entry->services;
            names.push_back(equal(slots[i].name, entry->name)
                            ? entry->name : text(slots[i].name));
        }
        // The normal disposal walk sees every materialized instance, even
        // those reached only via an implementation name or enumeration.
        if (!data.namedImplementations.emplace(entry->name, entry).second)
            throw css::uno::RuntimeException(u"duplicate service record"_ustr);
        row.cached = std::move(entry);
        ++opened;
        return row.cached;
    }
    Entry first(Data& data, OUString const& name) {
        // Chains are newest first. Preserve the earliest registration, with
        // a service always taking precedence over a matching implementation.
        Index best = 0;
        for (Index i = heads[bucket(name)]; i; i = slots[i-1].next) {
            const Slot& s = slots[i-1];
            if (!rows[s.row()].retired && (s.kind() == Service || (!best && s.kind() == Named))
                && equal(s.name, name))
                best = i;
        }
        if (best && slots[best-1].kind() == Service)
            return open(data, slots[best-1].row());
        if (auto it = data.services.find(name); it != data.services.end())
            return it->second[0];
        if (best)
            return open(data, slots[best-1].row());
        auto it = data.namedImplementations.find(name);
        return it == data.namedImplementations.end() ? Entry() : it->second;
    }
    void enumerate(Data& data, OUString const& name, Providers& result) {
        std::vector<Index> selected;
        for (Index i = heads[bucket(name)]; i; i = slots[i-1].next) {
            const Slot& s = slots[i-1];
            if (s.kind() == Service && !rows[s.row()].retired && equal(s.name, name))
                selected.push_back(s.row());
        }
        while (!selected.empty()) {
            result.push_back(open(data, selected.back()));
            selected.pop_back();
        }
        if (auto it = data.services.find(name); it != data.services.end())
            result.append(it->second.begin(), it->second.end());
    }
    void singletons(Data& data) {
        ImplementationMap values;
        for (auto const& s : slots)
            if (s.kind() == Singleton && !rows[s.row()].retired)
                values[text(s.name)].push_back(open(data, s.row()));
        data.singletons.swap(values);
    }
    void keys(Data const& data, ImplementationMap& values) const {
        for (auto const& s : slots)
            if (s.kind() == Service && !rows[s.row()].retired)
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
                static_cast<unsigned long>(slots.capacity()*sizeof(Slot)),
                static_cast<unsigned long>(rows.capacity()*sizeof(Row)));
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
