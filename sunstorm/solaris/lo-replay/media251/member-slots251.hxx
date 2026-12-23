// SPDX-License-Identifier: MPL-2.0
#pragma once
#include <algorithm>
#include <cassert>
#include <cstddef>
#include <memory>
#include <utility>

namespace configmgr {

// Keep two sibling pointers in the space of the old vector. The count
// selects the active union member. Only the index moves, never an Item.
template<class Item, class Alloc = std::allocator<Item*>>
class MemberSlots251 {
    struct External { Item** data; std::size_t capacity; };
    union Storage {
        Item* pair[2] = {};
        External heap;
    } storage;
    std::size_t count = 0;

    void drop() noexcept {
        if (count > 2)
            Alloc().deallocate(storage.heap.data, storage.heap.capacity);
    }
public:
    MemberSlots251() = default;
    MemberSlots251(const MemberSlots251&) = delete;
    MemberSlots251& operator=(const MemberSlots251&) = delete;
    ~MemberSlots251() { drop(); }
    void swap(MemberSlots251& other) noexcept {
        std::swap(storage, other.storage);
        std::swap(count, other.count);
    }
    std::size_t size() const { return count; }
    bool empty() const { return !count; }
    Item* const* begin() const { return count <= 2 ? storage.pair : storage.heap.data; }
    Item* const* end() const { return begin() + count; }
    Item* operator[](std::size_t i) const { return begin()[i]; }

    void insert(std::size_t i, Item* item, std::size_t hint) {
        assert(i <= count);
        if (count == 2 || (count > 2 && count == storage.heap.capacity)) {
            // The allocator checks the byte limit. The current pointer
            // array fits in size_t bytes, so twice its length fits too.
            static_assert(sizeof(Item*) >= 2);
            const auto capacity = std::max(count * 2, hint);
            Item** next = Alloc().allocate(capacity);
            auto* old = begin();
            std::copy_n(old, i, next);
            std::copy(old+i, old+count, next+i+1);
            next[i] = item;
            drop();
            storage.heap = External{next, capacity};
        } else {
            Item** data = count < 2 ? storage.pair : storage.heap.data;
            std::copy_backward(data+i, data+count, data+count+1);
            data[i] = item;
        }
        ++count;
    }
    void erase(std::size_t i) noexcept {
        assert(i < count);
        Item** data = count <= 2 ? storage.pair : storage.heap.data;
        std::copy(data+i+1, data+count, data+i);
        if (count == 3) {
            Item* a = data[0];
            Item* b = data[1];
            drop();
            storage.pair[0] = a;
            storage.pair[1] = b;
        }
        --count;
    }
};
}
