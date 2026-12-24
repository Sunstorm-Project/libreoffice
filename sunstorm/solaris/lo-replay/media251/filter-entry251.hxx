// Private storage for the filter registry. All access is under the cache lock.
// Standard records share immutable keys and keep the original UNO values.
// A complete or edited record always uses the ordinary descriptor.
class StoredItem251
{
    std::unique_ptr<CacheItem> m_item;
    css::uno::Sequence<OUString> m_keys;
    css::uno::Sequence<css::uno::Any> m_values;
    // Types add Name (string). Filters substitute Flags (long) for
    // the provider's list of names, or omit the field when it is void.
    css::uno::Any m_extra;
    // Six four-bit selectors. Zero for an ordinary, uncompressed row.
    sal_uInt32 m_columns = 0;
    void compactType251();
    const css::uno::Any& field251(sal_Int32 index) const;

public:
    StoredItem251() = default;
    bool pendingType251() const { return !m_item && !m_keys.hasElements(); }
    StoredItem251(const StoredItem251& other)
        : m_item(other.m_item ? std::make_unique<CacheItem>(*other.m_item) : nullptr)
        , m_keys(other.m_keys), m_values(other.m_values), m_extra(other.m_extra), m_columns(other.m_columns) {}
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
                  css::uno::Sequence<css::uno::Any> values, css::uno::Any extra)
        : m_keys(keys), m_values(std::move(values)), m_extra(std::move(extra))
    {
        assert(m_values.getLength() == m_keys.getLength());
        assert(!m_extra.hasValue() || m_extra.getValueTypeClass() == css::uno::TypeClass_STRING
               || m_extra.getValueTypeClass() == css::uno::TypeClass_LONG);
        if (m_values.getLength() == 6 && m_extra.getValueTypeClass() == css::uno::TypeClass_STRING)
            compactType251();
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
    static bool matchesValue251(const css::uno::Any&, const css::uno::Any&);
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
