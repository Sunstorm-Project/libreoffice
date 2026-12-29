// Share only exact typed constants. In particular a void property is
// distinct from an empty list, an empty string and a false boolean.
static const css::uno::Any* typeConstants251()
{
    static const css::uno::Any constants[] = {
        css::uno::Any(), css::uno::Any(OUString()),
        css::uno::Any(css::uno::Sequence<OUString>()),
        css::uno::Any(false), css::uno::Any(true)
    };
    return constants;
}

void StoredItem251::compactType251()
{
    auto& row = *m_standard;
    const auto* constants = typeConstants251();
    const auto* values = row.values.getConstArray();
    sal_uInt32 columns = 0;
    sal_Int32 kept = 0;
    for (sal_Int32 i = 0; i < 6; ++i)
    {
        const auto& v = values[i];
        unsigned code;
        switch (v.getValueTypeClass())
        {
            case css::uno::TypeClass_VOID: code = 8; break;
            case css::uno::TypeClass_STRING: code = v == constants[1] ? 9 : 0; break;
            case css::uno::TypeClass_SEQUENCE:
                code = v.getValueType() == constants[2].getValueType() && v == constants[2] ? 10 : 0;
                break;
            case css::uno::TypeClass_BOOLEAN: code = v == constants[3] ? 11 : 12; break;
            default: code = 0; break;
        }
        if (!code) code = ++kept;
        columns |= code << (4*i);
    }
    if (kept > 4) return;
    // The sequence can still be shared with a caller or an override.
    // Copy just the retained values and leave that snapshot untouched.
    css::uno::Sequence<css::uno::Any> packed(kept);
    auto* out = packed.getArray();
    for (sal_Int32 i = 0; i < 6; ++i)
        if (!(columns & (8u << (4*i)))) *out++ = values[i];
    row.values = std::move(packed);
    row.columns = columns;
}

const css::uno::Any& StoredItem251::field251(sal_Int32 index) const
{
    const auto& row = *m_standard;
    if (!row.columns) return row.values[index];
    const unsigned code = (row.columns >> (4*index)) & 15;
    return code >= 8 ? typeConstants251()[code - 8] : row.values[code - 1];
}

const css::uno::Any* StoredItem251::lookup(const OUString& key) const
{
    if (m_item)
    {
        auto it = m_item->find(key);
        return it == m_item->end() ? nullptr : &it->second;
    }
    if (!m_standard) return nullptr;
    const auto& row = *m_standard;
    if (key == PROPNAME_NAME)
        return row.extra.getValueTypeClass() == css::uno::TypeClass_STRING ? &row.extra : nullptr;
    if (key == PROPNAME_FLAGS)
        return row.extra.getValueTypeClass() == css::uno::TypeClass_LONG ? &row.extra : nullptr;
    for (sal_Int32 i = 0; i != row.keys.getLength(); ++i)
        if (key == row.keys[i])
            return &field251(i);
    return nullptr;
}

bool StoredItem251::matchesValue251(const css::uno::Any& request, const css::uno::Any& value)
{
    return isSubSet(request, value);
}

bool StoredItem251::matches(std::span<const css::beans::NamedValue> props, bool required) const
{
    for (const auto& prop : props)
    {
        auto value = lookup(prop.Name);
        if (bool(value && isSubSet(prop.Value, *value)) != required)
            return false;
    }
    return true;
}

CacheItem StoredItem251::snapshot() const
{
    if (m_item)
        return *m_item;
    CacheItem item;
    if (!m_standard) return item;
    const auto& row = *m_standard;
    // Preserve insertion order for the original hash and packed UNO sequences.
    if (const auto* name = lookup(PROPNAME_NAME))
        item[PROPNAME_NAME] = *name;
    for (sal_Int32 i = 0; i != row.keys.getLength(); ++i)
    {
        if (row.keys[i] != PROPNAME_FLAGS)
            item[row.keys[i]] = field251(i);
        else if (row.extra.hasValue())
            item[PROPNAME_FLAGS] = row.extra;
    }
    return item;
}
