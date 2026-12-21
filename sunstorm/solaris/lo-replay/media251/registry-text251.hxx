// SPDX-License-Identifier: MPL-2.0
#pragma once

#include <memory>
#include <mutex>
#include <utility>

namespace configmgr {

// Normal schema and user configuration parsers keep private storage.
// A filter fragment borrows one pair of caches from its registry.
struct RegistryText251 {
    struct Names { OUString items[64]; };
    struct Values { OUString items[128]; };
    std::unique_ptr<Names> names;
    std::unique_ptr<Values> values;

    OUString* nameSlots() {
        if (!names)
            names = std::make_unique<Names>();
        return names->items;
    }
    OUString* valueSlots() {
        if (!values)
            values = std::make_unique<Values>();
        return values->items;
    }
};

// Never retain parser state, spans, input handles or partially parsed XML.
// Transfer exclusive ownership outside of the parser. Nested loads can
// borrow independent storage without holding the mutex during decoding.
class RecordText251 {
    std::mutex guard;
    RegistryText251 idle;

public:
    RegistryText251 take() {
        std::lock_guard<std::mutex> hold(guard);
        return std::move(idle);
    }

    void put(RegistryText251 text) {
        std::lock_guard<std::mutex> hold(guard);
        if (!idle.names)
            idle.names = std::move(text.names);
        if (!idle.values)
            idle.values = std::move(text.values);
    }
};

}
