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
        assert(p && reinterpret_cast<std::uintptr_t>(p)%sst_strings::alignment == 0);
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
        for (auto* head : heads)
            assert(!head);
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
    for (unsigned n = 1; n <= sst_strings::limit; ++n) {
        auto slot = sst_strings::slotFor(n);
        auto stride = sst_strings::strideFor(slot);
        assert(stride >= n && stride <= (n+7)/8*8);
        assert(sst_strings::slotFor(stride) == slot);
        assert(stride % sst_strings::alignment == 0);
    }
#ifdef SST251_STRING_BANDS
    // Cross the 64-byte stride boundary. A borrower can outlive the
    // original owner, but must neither skip a class nor displace an exact fit.
    {
        auto large = make(72, 1, false);
        auto borrowed = make(64, 2, false);
        assert(sst_strings::pool.count == 1);
        large.dispose();
        auto small = make(56, 3, false);
        assert(sst_strings::pool.count == 2);
        auto adjacent = make(80, 4, false);
        auto exact = make(72, 5, false);
        assert(exact.p == large.p);
        borrowed.dispose();
        exact.dispose();
        small.dispose();
        adjacent.dispose();
        empty();
    }
#endif
    // Free almost all of every other chunk after making the retained
    // chunks partially available. New strings should leave the sparse
    // chunks free to drain when their last original owner goes away.
    for (unsigned size : {16u, 32u, 64u, 128u}) {
        const unsigned slots = (sst_strings::chunk-sizeof(sst_strings::Page))/size;
        const unsigned keep = (sst_strings::chunk+16)*5/8/size;
        constexpr unsigned pairs = 32;
        std::vector<Item> items, more;
        for (unsigned i = 0; i < pairs*2*slots; ++i)
            items.push_back(make(size, i, false));
        for (unsigned i = 0; i < pairs*2; ++i)
            for (unsigned j = i < pairs ? keep : 1; j < slots; ++j)
                items[i*slots+j].dispose();
        for (unsigned i = 0; i < pairs*(slots-keep); ++i)
            more.push_back(make(size, i, false));
        for (unsigned i = pairs; i < pairs*2; ++i)
            items[i*slots].dispose();
        std::printf("stride %u retained %zu chunks\n", size, sst_strings::pool.count);
#ifdef SST251_STRING_BANDS
        assert(sst_strings::pool.count == pairs);
#endif
        for (unsigned i = 0; i < pairs; ++i)
            for (unsigned j = 0; j < keep; ++j)
                items[i*slots+j].dispose();
        for (auto& item : more)
            item.dispose();
        empty();
    }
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
            for (unsigned i = step; i < large.size(); i += 7) {
                // Directory indices can become stale as empty chunks drain.
                assert(sst_strings::owner(large[i].p) == sst_strings::upper(large[i].p));
                large[i].dispose();
            }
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
#ifdef SST251_STRING_STATS
    assert(!sst_strings::usage.live && !sst_strings::usage.rounded);
    assert(sst_strings::usage.peak >= 24000*128);
    assert(sst_strings::usage.peakRounded >= sst_strings::usage.peak);
#endif
    std::puts("all size classes, reuse, external allocations, cross-thread release and empty checks passed");
}
