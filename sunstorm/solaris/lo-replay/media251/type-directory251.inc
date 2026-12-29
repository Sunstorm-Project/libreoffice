// SPDX-License-Identifier: MPL-2.0
// The type library already serializes registration, removal and lookup.
// An entry borrows the reference and its immutable, zero-terminated name.
// Only the reference address escapes a lookup, never an address in slots.
namespace {
class WeakMap_Impl {
    using Ref = typelib_TypeDescriptionReference;
    // Separate tags keep each reference naturally aligned on SPARC.
    // A tag contains hash bits 8..19 and the distance from the first
    // bucket. The distance saturates, never wraps. A tag hit still
    // requires pointer identity or the complete RTL name comparison.
    struct Slot { Ref* value = nullptr; };
    using Tag = unsigned short;
    static_assert(sizeof(Tag)==2 && sizeof(Slot)==sizeof(Ref*));
    static constexpr unsigned farSlot = 15;
    std::vector<Slot> slots;
    std::vector<Tag> tags;
    std::size_t used = 0;

    static unsigned hashName(const sal_Unicode* name) {
        // This hash never leaves the directory. Consume the terminated
        // name once, without a length scan or a V7 multiply helper.
        unsigned h = 0;
        while (*name)
            h = (h << 7) + h + *name++;
        // Spread nearby numeric suffixes across power-of-two buckets.
        h ^= h >> 16;
        h += h << 6;
        return h ^ (h >> 9);
    }
    static Tag tag(unsigned hash, std::size_t distance) {
        return static_cast<Tag>(((hash >> 4) & 0xfff0) |
                                (distance < farSlot ? distance : farSlot));
    }

    // Recover the bucket even across index zero. For normal directory
    // sizes the tag also contains the next growth bit. Never infer a
    // missing bit or an exact displacement from a saturated tag.
    unsigned home(std::size_t i, bool growing) const {
        const auto distance = tags[i] & farSlot;
        if (distance == farSlot ||
            (growing && (slots.size() < 256 || slots.size() >= (1u<<20))))
            return hashName(slots[i].value->pTypeName->buffer);
        auto bucket = (i-distance) & (slots.size()-1);
        return bucket | (static_cast<unsigned>(tags[i] & 0xfff0) << 4);
    }

    std::size_t locate(const sal_Unicode* name, unsigned hash) const {
        const auto mask = slots.size() - 1;
        auto i = hash & mask;
        while (slots[i].value) {
            if (tags[i] == tag(hash,(i-hash) & mask)) {
                const auto* candidate = slots[i].value->pTypeName->buffer;
                if (candidate == name || !rtl_ustr_compare(candidate, name))
                    break;
            }
            i = (i + 1) & mask;
        }
        return i;
    }
public:
#ifdef SST251_DIRECTORY_TEST
    friend struct DirectoryCheck251;
#endif
    std::size_t size() const { return used; }
    const auto& entries() const { return slots; }

    Ref* find(const sal_Unicode* name) const {
        return used ? slots[locate(name, hashName(name))].value : nullptr;
    }

    void put(Ref* value) {
        auto name = value->pTypeName->buffer;
        const auto hash = hashName(name);
        auto i = slots.empty() ? 0 : locate(name, hash);
        if (used && slots[i].value) {
            // A reference reaching zero on another thread may still be
            // awaiting the mutex. Its later removal must spare this entry.
            slots[i].value = value;
            return;
        }
        if (used >= slots.size() - slots.size() / 4) {
            std::vector<Slot> next(slots.empty() ? 32 : 2 * slots.size());
            std::vector<Tag> nextTags(next.size());
            const auto mask = next.size() - 1;
            for (std::size_t k=0; k<slots.size(); ++k) {
                if (!slots[k].value)
                    continue;
                const auto h = home(k,true);
                auto j = h & mask;
                while (next[j].value)
                    j = (j + 1) & mask;
                next[j] = slots[k];
                nextTags[j] = tag(h,(j-h) & mask);
            }
            slots.swap(next);
            tags.swap(nextTags);
            i = locate(name, hash);
        }
        slots[i].value = value;
        tags[i] = tag(hash,(i-hash) & (slots.size()-1));
        ++used;
    }

    void erase(const sal_Unicode* name, const void* value) {
        if (!used || !value)
            return;
        // Both release paths supply the object's own immutable name.
        // A replacement under the same name must survive a late release.
        const auto mask = slots.size() - 1;
        auto hole = hashName(name) & mask;
        while (slots[hole].value != value) {
            if (!slots[hole].value)
                return;
            hole = (hole + 1) & mask;
        }
        --used;
        // Move an entry only if its probe path crossed the hole. This
        // keeps misses bounded by an empty slot even after heavy churn.
        for (auto i = (hole + 1) & mask; slots[i].value; i = (i + 1) & mask) {
            const auto first = home(i,false);
            if (((hole - first) & mask) < ((i - first) & mask)) {
                slots[hole] = slots[i];
                tags[hole] = tag(first,(hole-first) & mask);
                hole = i;
            }
        }
        slots[hole] = {};
    }
};

// Preserve the existing 256 acquired descriptions and FIFO eviction.
// Unlink before release, as destruction can call back into the type library.
class TypeDescriptionList_Impl {
    static constexpr unsigned capacity = 256;
    typelib_TypeDescription* entries[capacity];
    unsigned first = 0, count = 0;
public:
    void makeRoom() {
        while (count == capacity)
            releaseFirst();
    }
    void push_back(typelib_TypeDescription* p) {
        assert(count < capacity);
        entries[(first + count) % capacity] = p;
        ++count;
    }
private:
    void releaseFirst() {
        auto p = entries[first];
        first = (first + 1) % capacity;
        --count;
        typelib_typedescription_release(p);
    }
public:
    void clear() {
        while (count)
            releaseFirst();
    }
};
}
