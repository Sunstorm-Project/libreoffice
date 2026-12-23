// SPDX-License-Identifier: MPL-2.0
namespace {
struct Property251
{
    sal_uInt16 id;
    sal_Int16 attributes;
    sal_uInt8 type;
    bool dependent;
};

constexpr Property251 data251[] = {
@DATA@
};

// Base IDs 1..172 and the sixteen font descriptor parts use separate
// ranges. Zero denotes an unassigned slot, including the gap between them.
constexpr unsigned slot251(sal_uInt16 id)
{
    return id <= 172 ? id : id >= 1000 && id <= 1015 ? id - 1000 + 173 : 0;
}

constexpr auto index251 = [] {
    std::array<sal_uInt8, 189> result{};
    for (unsigned i = 0; i < std::size(data251); ++i)
    {
        unsigned slot = slot251(data251[i].id);
        if (!slot || result[slot])
            throw "review toolkit property IDs";
        result[slot] = i + 1;
    }
    return result;
}();

const Property251* property251(sal_uInt16 id)
{
    unsigned entry = index251[slot251(id)];
    return entry ? data251 + entry - 1 : nullptr;
}

const OUString* names251()
{
    static constexpr OUString names[] = {
@NAMES@
    };
    static_assert(std::size(names) == std::size(data251));
    return names;
}
}

sal_uInt16 GetPropertyId(const OUString& name)
{
    const auto* first = names251();
    const auto* end = first + std::size(data251);
    const auto* found = std::lower_bound(first, end, name);
    return found != end && *found == name ? data251[found-first].id : 0;
}

const OUString& GetPropertyName(sal_uInt16 id)
{
    const auto* p = property251(id);
    assert(p && "Invalid PropertyId!");
    return p ? names251()[p-data251] : EMPTY_OUSTRING;
}

const css::uno::Type* GetPropertyType(sal_uInt16 id)
{
    const auto* p = property251(id);
    DBG_ASSERT(p, "Invalid PropertyId!");
    if (!p)
        return nullptr;
    switch (p->type)
    {
@TYPES@
    }
    return nullptr;
}

sal_Int16 GetPropertyAttribs(sal_uInt16 id)
{
    const auto* p = property251(id);
    DBG_ASSERT(p, "Invalid PropertyId!");
    return p ? p->attributes : 0;
}

bool DoesDependOnOthers(sal_uInt16 id)
{
    const auto* p = property251(id);
    DBG_ASSERT(p, "Invalid PropertyId!");
    return p && p->dependent;
}
