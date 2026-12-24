#pragma once
#include <array>
#include <cstddef>
#include <utility>

// The caller serializes lookup and holds the returned access through getByName.
// A miss resolves the parent before evicting anything. Never cache leaf values.
namespace sst251 {
template<class Key, class Ref, std::size_t Capacity = 32>
class AccessCache {
    static_assert(Capacity > 0 && Capacity <= 256);
    struct Slot {
        Key name;
        Ref access;
    };
    std::array<Slot, Capacity> slots{};
    std::array<unsigned char, Capacity> order{};
    std::array<unsigned char, Capacity> tags{};
    std::size_t count = 0;
    // Repeated generated configuration reads split the same path on every
    // call. Retain only short, owned leaf names, never values or child nodes.
    std::array<Key, 16> leaves{};

public:
    // LRU stack distance also predicts smaller caches for the same
    // successful request stream, without holding duplicate references.
    unsigned long queries = 0, misses16 = 0, misses32 = 0, misses = 0, evictions = 0;

    template<class View>
    Key leaf(View name) {
        if (name.empty() || name.size() > 48)
            return Key(name);
        auto& key = leaves[(name.size() ^ name.front() ^ (static_cast<unsigned>(name.back()) << 1)) & 15];
        if (!(key == name))
            key = Key(name);
        // The caller keeps an owning copy across any reentrant UNO call.
        return key;
    }

    template<class View, class Resolve>
    const Ref& lookup(View name, Resolve resolve, Ref& retired) {
        const unsigned char tag = static_cast<unsigned char>(
            name.size() ^ (name.empty() ? 0 : name.back()));
        auto position = [&] {
            std::size_t i = 0;
            while (i < count && (tags[order[i]] != tag || !(slots[order[i]].name == name)))
                ++i;
            return i;
        };
        auto i = position();
        const bool missing = i == count;
        if (missing) {
            Key owned(name);
            const auto before = queries;
            Ref next = resolve(owned);
            // A resolver may have populated or reordered the cache through
            // nested queries. Do not evict from a stale stack position.
            if (queries != before) {
                i = position();
                if (i < count) {
                    retired = std::move(next);
                    return promote(i, true);
                }
            }
            if (count == Capacity) {
                ++evictions;
                --i;
                retired = std::move(slots[order[i]].access);
            } else {
                order[i] = static_cast<unsigned char>(count++);
            }
            tags[order[i]] = tag;
            slots[order[i]] = {std::move(owned), std::move(next)};
        }
        return promote(i, missing);
    }

private:
    const Ref& promote(std::size_t i, bool missing) {
        ++queries;
        misses16 += missing || i >= 16;
        misses32 += missing || i >= 32;
        misses += missing;
        if (i != 0) {
            auto hot = order[i];
            do {
                order[i] = order[i-1];
            } while (--i != 0);
            order[0] = hot;
        }
        return slots[order[0]].access;
    }
};
}
