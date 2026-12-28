// SPDX-License-Identifier: MPL-2.0
// Only for a newly created document. Keep the order in which the DOM
// would acquire elements, including deletion and later reinsertion.
struct PendingMeta251 {
    using Pairs = std::vector<std::pair<OUString, OUString>>;
    Pairs elements;
    Pairs statistics;

    static bool plain(const OUString& text) {
        // Let the XML provider handle control characters and UTF-16
        // sequences whose round trip through its UTF-8 store may differ.
        for (char16_t c : std::u16string_view(text))
            if (c < 32 || (c >= 0xd800 && c <= 0xdfff) || c >= 0xfffe)
                return false;
        return true;
    }

    OUString get(std::u16string_view key) const {
        for (const auto& entry : elements)
            if (entry.first == key)
                return entry.second;
        return {};
    }

    bool set(const OUString& key, const OUString& text) {
        for (auto it = elements.begin(); it != elements.end(); ++it) {
            if (it->first != key) continue;
            if (it->second == text) return false;
            if (text.isEmpty()) elements.erase(it);
            else it->second = text;
            return true;
        }
        if (text.isEmpty()) return false;
        elements.emplace_back(key, text);
        return true;
    }

    void replaceStatistics(Pairs&& attrs) {
        // updateElement removes the previous node, then appends a new
        // one even for an empty attribute list. Only this marker is empty.
        for (auto it = elements.begin(); it != elements.end(); ++it) {
            if (!it->second.isEmpty()) continue;
            elements.erase(it);
            break;
        }
        elements.emplace_back(u"meta:document-statistic"_ustr, OUString());
        statistics = std::move(attrs);
    }

    OUString attribute(const OUString& key) const {
        // Repeated setAttributeNS on a single attribute keeps its last value.
        for (auto it = statistics.rbegin(); it != statistics.rend(); ++it)
            if (it->first == key)
                return it->second;
        return {};
    }
};
