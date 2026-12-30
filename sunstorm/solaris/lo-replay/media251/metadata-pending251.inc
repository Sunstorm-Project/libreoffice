// SPDX-License-Identifier: MPL-2.0
// Only for a newly created document. Keep the order in which the DOM
// would acquire elements, including deletion and later reinsertion.
struct PendingMeta251 {
    using Pairs = std::vector<std::pair<OUString, OUString>>;
    using List = css::uno::Sequence<OUString>;
    struct Entry {
        OUString name, text;
        List values;
    };
    std::vector<Entry> elements;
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
            if (entry.name == key)
                return entry.text;
        return {};
    }

    List list(std::u16string_view key) const {
        for (const auto& entry : elements)
            if (entry.name == key)
                return entry.values;
        return {};
    }

    bool set(const OUString& key, const OUString& text) {
        for (auto it = elements.begin(); it != elements.end(); ++it) {
            if (it->name != key) continue;
            if (it->text == text) return false;
            if (text.isEmpty()) elements.erase(it);
            else it->text = text;
            return true;
        }
        if (text.isEmpty()) return false;
        elements.push_back({key, text, {}});
        return true;
    }

    // Lists are replaced as one contiguous run. An unchanged sequence
    // retains its position, while a changed sequence moves to the end.
    bool setList(const OUString& key, const List& values) {
        for (auto it = elements.begin(); it != elements.end(); ++it) {
            if (it->name != key) continue;
            if (it->values == values) return false;
            elements.erase(it);
            if (values.hasElements()) elements.push_back({key, {}, values});
            return true;
        }
        if (!values.hasElements()) return false;
        elements.push_back({key, {}, values});
        return true;
    }

    void replaceStatistics(Pairs&& attrs) {
        // Only statistics have neither text nor a nonempty sequence.
        for (auto it = elements.begin(); it != elements.end(); ++it) {
            if (it->name != u"meta:document-statistic") continue;
            elements.erase(it);
            break;
        }
        elements.push_back({u"meta:document-statistic"_ustr, {}, {}});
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

// Operation-local. Both writers consume the same upstream conversions.
struct MetaExtras251 {
    std::pair<PendingMeta251::List, std::vector<PendingMeta251::Pairs>> user;
    std::array<std::pair<OUString, PendingMeta251::Pairs>, 3> links{{
        {u"meta:template"_ustr, {}},
        {u"meta:auto-reload"_ustr, {}},
        {u"meta:hyperlink-behaviour"_ustr, {}}
    }};
};
