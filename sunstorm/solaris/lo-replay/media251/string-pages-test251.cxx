// Host stress checks for the private string pool. Build with ASan and UBSan.
#include "string-pages251.hxx"
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdio>
#include <random>
#include <thread>
#include <vector>

namespace {
struct Item {
    unsigned char* p;
    std::size_t n;
    unsigned char marker;
    void check() const {
        assert(p && reinterpret_cast<std::uintptr_t>(p)%8 == 0);
        for (std::size_t i = 0; i < n; ++i)
            assert(p[i] == marker);
    }
    void dispose() {
        check();
        sst_strings::release(p);
    }
};

Item make(std::size_t n, unsigned int v, bool external) {
    auto* p = static_cast<unsigned char*>(external ? std::malloc(n) : sst_strings::allocate(n));
    assert(p);
    unsigned char marker = 1 + (v%255);
    std::memset(p, marker, n);
    return {p, n, marker};
}

void empty() {
    const auto& pool = sst_strings::pool;
    assert(pool.count == 0 && pool.table == pool.local);
    assert(pool.capacity == sst_strings::initial);
    for (auto& heads : pool.available)
        assert(!heads[0] && !heads[1]);
}

template<class F> void concurrent(F run) {
    std::array<std::thread, 6> workers;
    for (unsigned i = 0; i < workers.size(); ++i)
        workers[i] = std::thread(run, i);
    for (auto& t : workers)
        t.join();
}
}

int main() {
    sst_strings::release(nullptr);
    // Cross multiple directory growth thresholds, then free interleaved
    // slots from dense and sparse chunks and force a return to local storage.
    {
        std::vector<Item> large;
        for (unsigned i = 0; i < 24000; ++i)
            large.push_back(make(128, i, false));
        auto& pool = sst_strings::pool;
        assert(pool.count > 2*sst_strings::initial);
        for (std::size_t i = 0; i < pool.count; ++i)
            assert(sst_strings::upper(pool.table[i]) == i+1);
        for (unsigned step = 0; step < 7; ++step)
            for (unsigned i = step; i < large.size(); i += 7)
                large[i].dispose();
        empty();
    }
    std::array<std::vector<Item>, 6> rows;
    for (unsigned round = 0; round < 12; ++round) {
        concurrent([&](unsigned worker) {
            auto& row = rows[worker];
            std::mt19937 rng(1000*round+worker);
            for (unsigned i = 0; i < 4096; ++i) {
                auto n = i < 257 ? i+1 : 9+rng()%144;
                row.push_back(make(n, rng(), i%23 == 0));
            }
            std::shuffle(row.begin(), row.end(), rng);
        });
        concurrent([&](unsigned worker) {
            std::mt19937 rng(1000*round+worker+100);
            auto& row = rows[(worker+1)%rows.size()];
            for (unsigned i = 0; i < 16000; ++i) {
                auto& item = row[rng()%row.size()];
                item.dispose();
                item = make(1+rng()%160, rng(), i%29 == 0);
            }
            for (auto& item : row)
                item.check();
        });
        concurrent([&](unsigned worker) {
            auto& row = rows[(worker+2)%rows.size()];
            for (auto& item : row)
                item.dispose();
            row.clear();
        });
        empty();
    }
    for (unsigned n = 1; n <= 128; ++n) {
        std::vector<Item> row;
        for (unsigned i = 0; i < 1024; ++i)
            row.push_back(make(n, i, false));
        for (unsigned i = 0; i < row.size(); i += 2)
            row[i].dispose();
        for (unsigned i = 0; i < row.size(); i += 2)
            row[i] = make(n, i+1, false);
        for (auto& item : row)
            item.dispose();
        empty();
    }
    std::puts("all size classes, reuse, external allocations, cross-thread release and empty checks passed");
}
