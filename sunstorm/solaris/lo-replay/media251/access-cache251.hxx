#pragma once
#include <array>
#include <cstddef>
#include <utility>

// The caller serializes lookup and holds the returned access through getByName.
// A miss resolves the parent before evicting anything. Never cache leaf values.
namespace sst251 {
template<class Key, class Ref, std::size_t Capacity = 16>
class AccessCache {
    static_assert(Capacity > 0 && Capacity <= 256);
    struct Slot {
        Key name;
        Ref access;
    };
    std::array<Slot, Capacity> slots{};
    std::array<unsigned char, Capacity> order{};
    std::size_t count = 0;

public:
    template<class View, class Resolve>
    const Ref& lookup(View name, Resolve resolve, Ref& retired) {
        std::size_t i = 0;
        while (i < count && !(slots[order[i]].name == name))
            ++i;
        if (i == count) {
            Key owned(name);
            Ref next = resolve(owned);
            if (count == Capacity) {
                --i;
                retired = std::move(slots[order[i]].access);
            } else {
                order[i] = static_cast<unsigned char>(count++);
            }
            slots[order[i]] = {std::move(owned), std::move(next)};
        }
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
