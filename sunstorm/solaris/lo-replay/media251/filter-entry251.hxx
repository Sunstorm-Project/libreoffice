// Private storage for the filter registry. All access is under the cache lock.
// Standard records share immutable keys and keep the original UNO values.
// A complete or edited record always uses the ordinary descriptor.
class StoredItem251
{
    std::unique_ptr<CacheItem> m_item;
    css::uno::Sequence<OUString> m_keys;
    css::uno::Sequence<css::uno::Any> m_values;
    css::uno::Any m_name;

public:
    StoredItem251() = default;
    StoredItem251(const StoredItem251& other)
        : m_item(other.m_item ? std::make_unique<CacheItem>(*other.m_item) : nullptr)
        , m_keys(other.m_keys), m_values(other.m_values), m_name(other.m_name) {}
    StoredItem251(StoredItem251&&) = default;
    StoredItem251& operator=(StoredItem251&&) = default;
    StoredItem251& operator=(const StoredItem251& other)
    {
        if (this != &other)
            *this = StoredItem251(other);
        return *this;
    }
    StoredItem251& operator=(CacheItem item)
    {
        StoredItem251 next;
        next.m_item = std::make_unique<CacheItem>(std::move(item));
        return *this = std::move(next);
    }
    StoredItem251(const css::uno::Sequence<OUString>& keys,
                  css::uno::Sequence<css::uno::Any> values, const OUString* name)
        : m_keys(keys), m_values(std::move(values))
    {
        assert(m_values.getLength() <= m_keys.getLength());
        if (name)
            m_name <<= *name;
    }

    const css::uno::Any* lookup(const OUString& key) const;
    css::uno::Any getValue(const OUString& key) const
    {
        const auto* value = lookup(key);
        return value ? *value : css::uno::Any();
    }
    template<class T> T getUnpackedValueOrDefault(const OUString& key, const T& def) const
    {
        const auto* value = lookup(key);
        T result{};
        return value && (*value >>= result) ? result : def;
    }
    bool matches(std::span<const css::beans::NamedValue> props, bool required) const;
    CacheItem snapshot() const;
    CacheItem& edit()
    {
        if (!m_item)
            *this = snapshot();
        return *m_item;
    }
    void update(const CacheItem& item) { edit().update(item); }
};
