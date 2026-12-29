// Private storage for the filter registry. All access is under the cache lock.
// Standard records share immutable keys and keep the original UNO values.
// A complete or edited record always uses the ordinary descriptor.
class StoredItem251
{
    std::unique_ptr<CacheItem> m_item;
    // Name-only rows own neither payload. Keep the immutable projection
    // separate from the full descriptor, including in transaction copies.
    struct Standard {
        css::uno::Sequence<OUString> keys;
        css::uno::Sequence<css::uno::Any> values;
        // Name for types, converted Flags or void for filters.
        css::uno::Any extra;
        sal_uInt32 columns = 0;
        Standard(const css::uno::Sequence<OUString>& k,
                 css::uno::Sequence<css::uno::Any> v, css::uno::Any e)
            : keys(k), values(std::move(v)), extra(std::move(e)) {}
    };
    std::unique_ptr<Standard> m_standard;
    void compactType251();
    const css::uno::Any& field251(sal_Int32 index) const;

public:
    StoredItem251() = default;
    bool pendingType251() const { return !m_item && (!m_standard || !m_standard->keys.hasElements()); }
    StoredItem251(const StoredItem251& other)
        : m_item(other.m_item ? std::make_unique<CacheItem>(*other.m_item) : nullptr)
        , m_standard(other.m_standard ? std::make_unique<Standard>(*other.m_standard) : nullptr) {}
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
        : m_standard(std::make_unique<Standard>(keys, std::move(values), std::move(extra)))
    {
        assert(m_standard->values.getLength() == m_standard->keys.getLength());
        assert(!m_standard->extra.hasValue() || m_standard->extra.getValueTypeClass() == css::uno::TypeClass_STRING
               || m_standard->extra.getValueTypeClass() == css::uno::TypeClass_LONG);
        if (m_standard->values.getLength() == 6 && m_standard->extra.getValueTypeClass() == css::uno::TypeClass_STRING)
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
