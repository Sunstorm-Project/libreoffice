// SPDX-License-Identifier: MPL-2.0
namespace inherited251 {
#include "inherited-names251.hxx"

// A provider can supply a different interface with the same name.
// Compare the complete owner and actual parent member, including lengths.
// The remaining suffix is fixed by the single base and member position.
static rtl_uString* match(Entry entry, rtl_uString const* prefix) {
    if (prefix->length != entry.prefix)
        return nullptr;
    auto bytes = reinterpret_cast<unsigned char const*>(&words);
    auto value = reinterpret_cast<rtl_uString const*>(bytes + entry.offset);
    for (sal_Int32 i = 0; i < prefix->length; ++i)
        if (prefix->buffer[i] != value->buffer[i])
            return nullptr;
    return const_cast<rtl_uString*>(value);
}

static Entry const* find(rtl_uString const* owner, sal_Int32 count) {
    constexpr auto mask = std::size(groups) - 1;
    auto hash = static_cast<unsigned>(rtl_ustr_hashCode(owner->buffer));
    auto slot = (hash ^ (hash >> 16)) & mask;
    while (groups[slot].count) {
        auto const& g = groups[slot];
        if (g.hash == hash && g.count == count && match(entries[g.first], owner))
            return entries + g.first + 1;
        slot = (slot + 1) & mask;
    }
    return nullptr;
}
}
