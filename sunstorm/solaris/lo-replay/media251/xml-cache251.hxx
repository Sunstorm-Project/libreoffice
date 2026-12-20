#pragma once
#include <array>
#include <cstring>
#include <memory>
#include <mutex>
#include <optional>
#include <string_view>

namespace {
template<class T, unsigned Count>
class TokenCache251 {
    using Block = std::array<std::optional<T>, 16>;
    std::array<std::unique_ptr<Block>, (Count+15)/16> blocks;
    std::mutex lock;
public:
    // References escape into the XML API. Never evict a published value.
    template<class Factory>
    const T& get(unsigned i, Factory make) {
        std::lock_guard guard(lock);
        auto& block = blocks[i/16];
        if (!block) block = std::make_unique<Block>();
        auto& value = (*block)[i%16];
        if (!value) value.emplace(make(i));
        return *value;
    }
};
}
