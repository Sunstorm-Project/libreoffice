// SPDX-License-Identifier: MPL-2.0
#pragma once
#include <cstddef>
#include <string_view>
#include <optional>
#include <utility>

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
        if (!order || name.empty() || name.size() > 65535)
            return nullptr;
        // Match lookup() in command-index251.py. Low hash bits select a
        // bucket. Spare high bits reject collisions before touching keys.
        unsigned hash = 0;
        for (char16_t c : name)
            hash = hash * 31 + c;
        hash = (hash ^ (hash >> 16)) & 65535;
        const unsigned bucket = 2 + (hash & order[0]), mask = order[1];
        for (unsigned pos = order[bucket]; pos < order[bucket + 1]; ++pos)
        {
            const unsigned slot = order[pos];
            if ((slot ^ hash) & ~mask)
                continue;
            const Entry& item = entries[slot & mask];
            const char* key = keys + item.key;
            std::size_t n = 0;
            while (n < name.size() && key[n] && name[n] == static_cast<unsigned char>(key[n]))
                ++n;
            if (n == name.size() && !key[n])
                return &item;
        }
        return nullptr;
    }

    enum class Flag : unsigned { Experimental, Rotate = 2, Mirror = 4 };

    // The first definition owns experimental status, even when false.
    // Rotation and mirroring use the union of local and generic lists.
    template<class Generic>
    std::optional<bool> flag(std::u16string_view name, Flag which, Generic generic) const
    {
        if (const auto* item = find(name))
        {
            if (which == Flag::Experimental)
                return item->experimental();
            if (item->properties & static_cast<unsigned>(which))
                return true;
        }
        return generic();
    }

    // Each instance belongs to one immutable catalog. The owner holds
    // its mutex. A hit copies a shared UNO sequence, never a mutable slot.
    template<class Value> class Recent
    {
        struct Slot
        {
            const Entry* entry = nullptr;
            Value value{};
        };
        Slot slots[16];
    public:
        template<class Create> Value get(const Entry& entry, Create create)
        {
            auto& slot = slots[(entry.key ^ (entry.key >> 4)) & 15];
            if (slot.entry != &entry)
            {
                auto result = create();
                slot.value = std::move(result);
                slot.entry = &entry;
            }
            return slot.value;
        }
    };

    // Count in the compact metadata before touching any URL. Fill one
    // final sequence, preserving the local and generic enumeration order.
    template<class Sequence, class Convert>
    Sequence names(unsigned mask, const Sequence& extra, Convert convert) const
    {
        unsigned n = 0;
        for (unsigned i = 0; i < count; ++i)
            n += matches(entries[i], mask);
        Sequence result(n + extra.getLength());
        auto* output = result.getArray();
        visit(mask, [&](auto key, unsigned) { *output++ = convert(key); });
        for (const auto& name : extra)
            *output++ = name;
        return result;
    }

    static bool matches(const Entry& e, unsigned mask)
    {
        return mask ? (mask & e.properties) != 0 : !e.popup();
    }

    template<class F> void visit(unsigned mask, F callback) const
    {
        for (unsigned i = 0; i < count; ++i)
        {
            const auto& e = entries[i];
            if (matches(e, mask))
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
