// SPDX-License-Identifier: MPL-2.0
// The URL chain uses folded keys and preference order. The same records in
// directory order answer exact UNO subset queries without reopening providers.
class ExtensionIndex251
{
    struct Row
    {
        OUString extension;
        OUString type;
        size_t next;
    };
    std::vector<Row> rows;
    size_t heads[128]{};

    static size_t bucket(const OUString& key) { return key.hashCode() & 127; }
public:
    void add(const OUString& key, const OUString& type, bool preferred, size_t typeCount)
    {
        if (rows.empty())
            rows.reserve(typeCount + typeCount / 2);
        auto folded = key.toAsciiLowerCase();
        auto& head = heads[bucket(folded)];
        size_t last = 0;
        bool duplicate = false;
        for (size_t i = head; i; i = rows[i-1].next)
        {
            if (rows[i-1].type == type && rows[i-1].extension.toAsciiLowerCase() == folded)
            {
                if (rows[i-1].extension == key)
                    return;
                // A second spelling participates only in exact predicates.
                duplicate = true;
                break;
            }
            last = i;
        }
        rows.push_back({key, type, preferred ? head : 0});
        if (duplicate)
            return;
        if (preferred || !last)
            head = rows.size();
        else
            rows[last-1].next = rows.size();
    }

    template<typename Visit> void each(const OUString& key, Visit visit) const
    {
        for (size_t i = heads[bucket(key)]; i; i = rows[i-1].next)
            if (rows[i-1].extension.toAsciiLowerCase() == key)
                visit(rows[i-1].type);
    }

    // registerURL251 appends one complete type at a time. Empty requests
    // also match types with no extensions, so the caller handles them.
    void subset(const css::uno::Sequence<OUString>& requested,
                std::vector<OUString>& hits) const
    {
        for (size_t first = 0, end; first < rows.size(); first = end)
        {
            end = first + 1;
            while (end < rows.size() && rows[first].type == rows[end].type)
                ++end;
            bool match = true;
            for (const auto& key : requested)
            {
                size_t i = first;
                while (i < end && rows[i].extension != key)
                    ++i;
                if (i == end)
                {
                    match = false;
                    break;
                }
            }
            if (match)
                hits.push_back(rows[first].type);
        }
    }
};
