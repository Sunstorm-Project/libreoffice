// XML still passes the normal registry parser. Own the decoded names in a
// compact index until a service, implementation or singleton is requested.
// Only bootstrap writes without the manager lock. No entry holds XML spans.
struct cppuhelper::ServiceManager::Data::Catalog251 {
    using Entry = std::shared_ptr<Implementation>;
    using Index = std::size_t;
    enum Kind { Named, Service, Singleton };

    struct Name {
        Index offset;
        sal_Int32 length; // negative means a non-ASCII value in wide
    };
    struct Slot {
        Name name;
        Index row;
        Index next; // one-based bucket link
        Kind kind;
    };
    struct Row {
        Index first;
        Implementation::Origin origin;
        OString symbol;
        Implementation::Form form;
        bool single;
        bool retired;
        Entry cached;
    };

    std::vector<char> bytes;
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
        bytes.reserve(61440);
    }
    Name save(OUString const& value) {
        const Index start = bytes.size();
        for (sal_Int32 i = 0; i != value.getLength(); ++i) {
            if (value[i] >= 128) {
                bytes.resize(start);
                wide.push_back(value);
                return {wide.size() - 1, -1};
            }
            bytes.push_back(static_cast<char>(value[i]));
        }
        return {start, value.getLength()};
    }
    OUString text(Name key) const {
        return key.length < 0 ? wide[key.offset] :
            OUString(bytes.data()+key.offset, key.length, RTL_TEXTENCODING_ASCII_US);
    }
    bool equal(Name key, OUString const& name) const {
        if (key.length < 0)
            return wide[key.offset] == name;
        if (key.length != name.getLength())
            return false;
        for (sal_Int32 i = 0; i < key.length; ++i)
            if (bytes[key.offset+i] != name[i])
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
        slots.push_back({key, rows.size()-1, head, kind});
        head = slots.size();
    }
    Row* named(OUString const& name) {
        for (Index i = heads[bucket(name)]; i; i = slots[i-1].next) {
            const Slot& s = slots[i-1];
            if (s.kind == Named && !rows[s.row].retired && equal(s.name, name))
                return &rows[s.row];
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
        for (Index i = row.first+1; i < slots.size() && slots[i].row == index; ++i) {
            auto& names = slots[i].kind == Singleton ? entry->singletons : entry->services;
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
            if (!rows[s.row].retired && (s.kind == Service || (!best && s.kind == Named))
                && equal(s.name, name))
                best = i;
        }
        if (best && slots[best-1].kind == Service)
            return open(data, slots[best-1].row);
        if (auto it = data.services.find(name); it != data.services.end())
            return it->second[0];
        if (best)
            return open(data, slots[best-1].row);
        auto it = data.namedImplementations.find(name);
        return it == data.namedImplementations.end() ? Entry() : it->second;
    }
    void enumerate(Data& data, OUString const& name, Providers& result) {
        std::vector<Index> selected;
        for (Index i = heads[bucket(name)]; i; i = slots[i-1].next) {
            const Slot& s = slots[i-1];
            if (s.kind == Service && !rows[s.row].retired && equal(s.name, name))
                selected.push_back(s.row);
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
            if (s.kind == Singleton && !rows[s.row].retired)
                values[text(s.name)].push_back(open(data, s.row));
        data.singletons.swap(values);
    }
    void keys(Data const& data, ImplementationMap& values) const {
        for (auto const& s : slots)
            if (s.kind == Service && !rows[s.row].retired)
                values.try_emplace(text(s.name));
        for (auto const& item : data.services)
            values.try_emplace(item.first);
    }
    void trace(Data const& data, char const* phase) const {
        if (std::getenv("SST251_UI_TRACE"))
            std::fprintf(stderr, "catalog251 %s %lu %lu %lu %lu %lu %lu\n", phase,
                static_cast<unsigned long>(rows.size()),
                static_cast<unsigned long>(opened),
                static_cast<unsigned long>(hits),
                static_cast<unsigned long>(bytes.size()),
                static_cast<unsigned long>(data.services.size()),
                static_cast<unsigned long>(removed));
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
