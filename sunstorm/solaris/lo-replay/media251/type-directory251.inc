// SPDX-License-Identifier: MPL-2.0
// The type library already serializes registration, removal and lookup.
// An entry borrows the reference and its immutable, zero-terminated name.
// Only the reference address escapes a lookup, never an address in slots.
namespace {
class WeakMap_Impl {
    using Ref = typelib_TypeDescriptionReference;
    // Keep the hash by the pointer. A collision on the bucket alone
    // must not make us read a different type's name or descriptor.
    struct Slot {
        Ref* value = nullptr;
        unsigned hash = 0;
    };
    std::vector<Slot> slots;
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
    std::size_t locate(const sal_Unicode* name, unsigned hash) const {
        const auto mask = slots.size() - 1;
        auto i = hash & mask;
        while (slots[i].value) {
            if (slots[i].hash == hash) {
                const auto* candidate = slots[i].value->pTypeName->buffer;
                if (candidate == name || !rtl_ustr_compare(candidate, name))
                    break;
            }
            i = (i + 1) & mask;
        }
        return i;
    }
public:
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
            const auto mask = next.size() - 1;
            for (const auto& slot : slots) {
                if (!slot.value)
                    continue;
                auto j = slot.hash & mask;
                while (next[j].value)
                    j = (j + 1) & mask;
                next[j] = slot;
            }
            slots.swap(next);
            i = locate(name, hash);
        }
        slots[i] = {value, hash};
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
            const auto first = slots[i].hash & mask;
            if (((hole - first) & mask) < ((i - first) & mask)) {
                slots[hole] = slots[i];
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
