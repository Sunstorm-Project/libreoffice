// SPDX-License-Identifier: MPL-2.0
// Replay string-trace251.py with the selected private SAL allocator header.
// Count requested backing storage, excluding malloc overhead and RSS.
#include <string-pages251.hxx>
#include <algorithm>
#include <cstdio>
#include <ctime>
#include <fstream>
#include <stdexcept>
#include <vector>

namespace {
using namespace sst_strings;
struct Event { std::size_t id, size; };
struct Entry { void* ptr; std::size_t size; };

void check(bool ok) {
    if (!ok) throw std::runtime_error("invalid string trace or allocator state");
}

void replay(const std::vector<Event>& events, std::vector<Entry>& entries, bool measure) {
    std::size_t live = 0, large = 0, peak = 0, cumulative = 0, mark = 0, chunksCreated = 0;
    auto backing = [] {
        return pool.count*chunk + (pool.table == pool.local ? 0 : pool.capacity*sizeof(Page*));
    };
    for (auto e : events) {
        if (!e.id) {
            if (measure)
                std::printf("mark %zu requested %zu live %zu large %zu chunks %zu backing %zu peak %zu\n",
                            ++mark, cumulative, live, large, pool.count, backing(), peak);
            continue;
        }
        auto& item = entries[e.id];
        if (e.size) {
            check(!item.ptr);
            const auto before = measure ? pool.count : 0;
            item = {allocate(e.size), e.size};
            check(item.ptr);
            if (measure) {
                chunksCreated += pool.count > before;
                cumulative += e.size;
                live += e.size;
                if (e.size > limit) large += e.size;
                peak = std::max(peak, backing()+large);
            }
        } else {
            check(item.ptr);
            if (measure) {
                live -= item.size;
                if (item.size > limit) large -= item.size;
            }
            release(item.ptr);
            item = {};
        }
    }
    if (measure)
        std::printf("chunks created %zu\n", chunksCreated);
    for (auto& item : entries) {
        if (item.ptr) release(item.ptr);
        item = {};
    }
    check(!pool.count && pool.table == pool.local);
}
}

int main(int argc, char** argv) {
    check(argc == 2);
    std::ifstream input(argv[1]);
    std::vector<Event> events;
    std::size_t count = 0, markers = 0;
    Event e;
    while (input >> e.id) {
        check(bool(input >> e.size));
        if (!e.id) {
            check(!e.size);
            ++markers;
        } else if (e.size) {
            ++count;
            check(e.id == count);
        } else check(e.id <= count);
        events.push_back(e);
    }
    check(input.eof() && count && markers);
    std::vector<Entry> entries(count+1);
    replay(events, entries, true);
    std::vector<double> timings;
    constexpr unsigned loops = 100;
    for (unsigned i = 0; i < 9; ++i) {
        auto start = std::clock();
        for (unsigned j = 0; j < loops; ++j) replay(events, entries, false);
        timings.push_back(1e6*(std::clock()-start)/CLOCKS_PER_SEC/loops);
    }
    std::sort(timings.begin(), timings.end());
    std::printf("median host CPU us %.2f\n", timings[4]);
}
