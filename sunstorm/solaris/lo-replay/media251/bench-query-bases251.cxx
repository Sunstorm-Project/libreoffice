// SPDX-License-Identifier: MPL-2.0
// Single-thread host fixture. Count requests, excluding allocator overhead,
// preloaded UTF-16 strings and adjacency lists. No runtime hooks in the suite.
#include "query-bases251.hxx"
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <iostream>
#include <new>
#include <string>

namespace {
std::size_t live, peak, calls, comparisons, hashes;
struct alignas(std::max_align_t) Header { std::size_t size; };
}

void* operator new(std::size_t n) {
    if (n > std::numeric_limits<std::size_t>::max() - sizeof(Header))
        throw std::bad_alloc();
    auto p = static_cast<Header*>(std::malloc(sizeof(Header) + n));
    if (!p) throw std::bad_alloc();
    p->size = n;
    live += n;
    if (live > peak) peak = live;
    ++calls;
    return p + 1;
}
void* operator new[](std::size_t n) { return ::operator new(n); }
void operator delete(void* v) noexcept {
    if (!v) return;
    auto p = static_cast<Header*>(v) - 1;
    live -= p->size;
    std::free(p);
}
void operator delete(void* v, std::size_t) noexcept { ::operator delete(v); }
void operator delete[](void* v) noexcept { ::operator delete(v); }
void operator delete[](void* v, std::size_t) noexcept { ::operator delete(v); }

std::vector<std::u16string> names;
struct Name {
    int id;
    bool operator<(Name n) const { ++comparisons; return names[id] < names[n.id]; }
    bool operator==(Name n) const { ++comparisons; return names[id] == names[n.id]; }
};
template<> struct std::hash<Name> {
    std::size_t operator()(Name x) const {
        ++hashes;
        auto const& s = names[x.id];
        std::uint32_t h = s.size();
        for (auto c : s) h = h*37 + c;
        return h;
    }
};
std::vector<std::vector<Name>> parents;
struct Provider {
    bool root(Name x) { return x.id == 0; }
    [[noreturn]] void invalid(Name) { std::abort(); }
    auto bases(Name x) { return parents[x.id]; }
};

template<typename Graph>
void scan(Graph& graph) {
    enum class Result { Found, Absent, Registered };
    for (int width : {1,4,16,64}) {
        hashes=comparisons=0;
        unsigned hits=0, runs=0;
        const auto allocated=calls;
        for (int start=1;start<int(names.size());start+=width) {
            const int end=std::min(start+width,int(names.size()));
            for (int j=0;j<int(names.size());++j) {
                int offset=0;
                for (int i=start;i<end;++i) {
                    ++runs;
#ifdef SST251_RUNS
                    Name top;
                    auto result=graph.template lookupRun<Result>(i,end,Name{j},offset,
                        [&](int index,int& base) {
                            top.id=index;
                            base=index*8;
                            return &top;
                        });
                    assert(result!=Result::Registered);
                    if (result==Result::Found) { ++hits; break; }
#else
                    offset=i*8;
                    if (graph.lookup({i},{j},offset)) { ++hits; break; }
#endif
                }
            }
        }
        assert(calls==allocated);
        std::printf("width %d runs %u hits %u comparisons %zu hashes %zu\n",
                    width,runs,hits,comparisons,hashes);
    }
}

int main() {
    std::string name;
    int n;
    while (std::cin >> name >> n) {
        names.emplace_back(name.begin(), name.end());
        parents.emplace_back(n);
        for (auto& base : parents.back()) assert(std::cin >> base.id);
    }
    assert(names.size() == 1728);
    const auto initial = live;
    peak = live;
    calls = 0;
    {
        sst_query251::Bases<Name, int, Provider> graph({});
        std::puts("queries live_B peak_B calls");
        for (int i = 1; i < int(names.size()); ++i) {
            int offset = 0;
            assert(!graph.lookup({i}, {0}, offset));
            if ((i & (i-1)) == 0 || i+1 == int(names.size()))
                std::printf("%d %zu %zu %zu\n", i, live-initial, peak-initial, calls);
        }
        const auto allocated = calls;
        comparisons = hashes = 0;
        int hits = 0;
        for (int i = 1; i < int(names.size()); ++i)
            for (int j = 0; j < int(names.size()); ++j) {
                int offset = 0;
                hits += graph.lookup({i}, {j}, offset);
            }
        assert(hits == 1231 && calls == allocated);
        std::printf("hits %d comparisons %zu hashes %zu\n", hits, comparisons, hashes);
        scan(graph);
    }
    assert(live == initial);
}
