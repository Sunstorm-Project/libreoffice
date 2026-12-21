const css::uno::Any* StoredItem251::lookup(const OUString& key) const
{
    if (m_item)
    {
        auto it = m_item->find(key);
        return it == m_item->end() ? nullptr : &it->second;
    }
    if (key == PROPNAME_NAME)
        return m_name.hasValue() ? &m_name : nullptr;
    for (sal_Int32 i = 0; i != m_values.getLength(); ++i)
        if (key == m_keys[i])
            return &m_values[i];
    return nullptr;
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
    // Preserve insertion order for the original hash and packed UNO sequences.
    if (m_name.hasValue())
        item[PROPNAME_NAME] = m_name;
    for (sal_Int32 i = 0; i != m_values.getLength(); ++i)
        item[m_keys[i]] = m_values[i];
    return item;
}
