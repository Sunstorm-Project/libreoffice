// SPDX-License-Identifier: MPL-2.0
// Only extension lookups are keyed. Wildcard iteration uses the original
// registration order and remains in the URL pattern map.
class ExtensionIndex251
{
    struct Row
    {
        OUString extension;
        OUString type;
        size_t next;
    };
    // One-based links survive growth and copying of the filter cache.
    std::vector<Row> rows;
    size_t heads[128]{};

    static size_t bucket(const OUString& key) { return key.hashCode() & 127; }
public:
    void add(const OUString& key, const OUString& type, bool preferred, size_t typeCount)
    {
        // The SS2 catalogue has 266 entries for 185 types. This is a
        // capacity hint only. Custom registrations may grow beyond it.
        if (rows.empty())
            rows.reserve(typeCount + typeCount / 2);
        auto& head = heads[bucket(key)];
        size_t last = 0;
        for (size_t i = head; i; i = rows[i-1].next)
        {
            const auto& row = rows[i-1];
            if (row.extension == key && row.type == type)
                return;
            last = i;
        }
        // Publish only after successful allocation. For each key the first
        // occurrence wins, later preferred registrations precede older ones.
        rows.push_back({key, type, preferred ? head : 0});
        if (preferred || !last)
            head = rows.size();
        else
            rows[last-1].next = rows.size();
    }

    template<typename Visit> void each(const OUString& key, Visit visit) const
    {
        for (size_t i = heads[bucket(key)]; i; i = rows[i-1].next)
            if (rows[i-1].extension == key)
                visit(rows[i-1].type);
    }
};
