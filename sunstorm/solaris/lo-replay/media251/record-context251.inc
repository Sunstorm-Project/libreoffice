// SPDX-License-Identifier: MPL-2.0
// One immutable binding per run of sibling records in a parser. Nothing
// here owns the parser. Different layers, owners and templates never mix.
struct RecordContext251 final : salhelper::SimpleReferenceObject {
    Data* const data;
    rtl::Reference<Node> const schema;
    rtl::Reference<RecordSource251> const source;
    int const layer;
    // Bound to the immutable schema above. No row or UNO client owns
    // these borrowed pointers. Only indexed discovery allocates the table.
    struct Fields {
        sal_Int32 count;
        Node const* defaults[6];
    };
    std::unique_ptr<Fields> fields;

    RecordContext251(Data& d, rtl::Reference<Node> const& seed, RecordSource251* file, int n):
        data(&d), schema(seed), source(file), layer(n) {}

    static rtl::Reference<RecordContext251> const& bind(
        rtl::Reference<RecordContext251>& slot, Data& d,
        rtl::Reference<Node> const& seed, RecordSource251* file, int n)
    {
        if (!slot || slot->data != &d || slot->schema != seed
            || slot->source.get() != file || slot->layer != n)
            slot = new RecordContext251(d, seed, file, n);
        return slot;
    }
};

struct FilterPart251 {
    rtl::Reference<RecordContext251> context;
    xmlreader::Span span;
    std::unique_ptr<FilterPart251> next;
};

struct FilterRecord251 {
    FilterPart251 first;
    css::uno::Sequence<css::uno::Any> standard;
    FilterRecord251(rtl::Reference<RecordContext251> const& ctx, xmlreader::Span span):
        first{ctx, span, {}} {}
};

// A separate owner also destroys a partially populated directory if
// cloning a group throws. Only switch storage after successful parsing.
class GroupState251 {
    union {
        NodeMap members;
        FilterRecord251 record;
    };
    bool pending = false;
public:
    // Keep the three state flags together. The SPARC payload is five
    // words in either state, including a shared context for pending data.
    bool loading = false;
    bool fields = false;
    // The first type scan hands its sequence to the filter cache. Retain
    // a configuration copy only after observing an actual second reader.
    bool scanned = false;
    GroupState251() noexcept : members() {}
    GroupState251(GroupState251 const&) = delete;
    GroupState251& operator=(GroupState251 const&) = delete;
    ~GroupState251() {
        if (pending) record.~FilterRecord251();
        else members.~NodeMap();
    }
    FilterRecord251* deferred() noexcept { return pending ? &record : nullptr; }
    NodeMap& directory() noexcept {
        assert(!pending);
        return members;
    }
    void defer(rtl::Reference<RecordContext251> const& ctx, xmlreader::Span span, bool indexed) {
        assert(!pending && members.empty() && !members.owner251);
        members.~NodeMap();
        try {
            ::new (static_cast<void*>(&record)) FilterRecord251(ctx, span);
            fields = indexed;
            pending = true;
        } catch (...) {
            ::new (static_cast<void*>(&members)) NodeMap();
            throw;
        }
    }
    void publish(NodeMap& complete) noexcept {
        static_assert(std::is_nothrow_default_constructible_v<NodeMap>);
        assert(pending);
        record.~FilterRecord251();
        ::new (static_cast<void*>(&members)) NodeMap();
        pending = loading = fields = scanned = false;
        members.take251(complete);
    }
};
