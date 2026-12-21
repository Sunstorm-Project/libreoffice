// SPDX-License-Identifier: MPL-2.0
#pragma once
#include <cstddef>
#include <string_view>

// Keys and flags are hot during menu and image enumeration. Keep the
// UTF-8 labels and URLs separate until a command actually needs them.
struct SstCommandCatalog
{
    struct Entry
    {
        unsigned short fields;
        unsigned short key;
        unsigned char properties;
        unsigned char flags;
        bool popup() const { return (flags & 1) != 0; }
        bool experimental() const { return (flags & 2) != 0; }
    };
    static_assert(sizeof(Entry) == 6);

    const char* keys = nullptr;
    const char* values = nullptr;
    const Entry* entries = nullptr;
    const unsigned short* order = nullptr;
    unsigned count = 0;
    unsigned unique = 0;

    const Entry* find(std::u16string_view name) const
    {
        unsigned lo = 0, hi = unique;
        while (lo < hi)
        {
            unsigned mid = lo + (hi - lo) / 2;
            const Entry& item = entries[order[mid]];
            const char* key = keys + item.key;
            std::size_t n = 0;
            while (n < name.size() && key[n] && name[n] == static_cast<unsigned char>(key[n]))
                ++n;
            if (n == name.size() && !key[n])
                return &item;
            if (n == name.size() || name[n] < static_cast<unsigned char>(key[n]))
                hi = mid;
            else
                lo = mid + 1;
        }
        return nullptr;
    }

    template<class F> void visit(unsigned mask, F callback) const
    {
        for (unsigned i = 0; i < count; ++i)
        {
            const auto& e = entries[i];
            if (mask ? (mask & e.properties) != 0 : !e.popup())
                callback(std::string_view(keys + e.key), e.properties);
        }
    }

    template<class Info, class Convert> void decode(const Entry& e, Info& info, Convert convert) const
    {
        const char* p = values + e.fields;
        auto next = [&]() {
            std::string_view text(p);
            p += text.size() + 1;
            return convert(text);
        };
        info.aLabel = next();
        info.aContextLabel = next();
        info.aPopupLabel = next();
        info.aTooltipLabel = next();
        info.aTargetURL = next();
        info.bPopup = e.popup();
        info.bIsExperimental = e.experimental();
        info.nProperties = e.properties;
    }
};
