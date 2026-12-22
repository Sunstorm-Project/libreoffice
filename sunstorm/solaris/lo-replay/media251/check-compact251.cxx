// Compile against both versions of compact251.hxx in separate directories.
#include "compact251.hxx"
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <random>
#include <thread>
#include <vector>

struct Value { unsigned id, padding[7]; };
using Arena = configmgr::Pages251<Value>;

static void exercise() {
    Arena pool;
    constexpr auto n=Arena::count;
    std::vector<Value*> live;
    auto add=[&] {
        unsigned id=live.size();
        live.push_back(::new(pool.get()) Value{id,{}});
    };
    auto drop=[&](unsigned i) {
        Value*& p=live[i];
        assert(p && p->id==i);
        p->~Value();
        pool.put(p);
        p=nullptr;
    };
    for(unsigned i=0;i<16*n;++i)add();
    assert(pool.index.size()==16);
    for(unsigned i=0;i<16*n;++i)
        if(i%n < (i<8*n ? n/4 : n*7/8))drop(i);
    for(unsigned i=0;i<8*(n/4);++i)add();
    for(unsigned i=8*n;i<16*n;++i)
        if(live[i])drop(i);
    std::printf("live chunks after sparse drain: %zu\n",pool.index.size());
#ifndef CONTROL251
    assert(pool.index.size()==8);
#endif
    for(unsigned i=0;i<live.size();++i)
        if(live[i])drop(i);
    assert(pool.index.empty());
#ifndef CONTROL251
    assert(pool.index.capacity()==0);
    for(auto* p:pool.available)assert(!p);
#endif
}

// Sizes on either side of an object alignment boundary, including
// a tiny slot that must fit a pointer and a nearly half-page slot.
template<unsigned N, unsigned A> static void checkSlots() {
    struct alignas(A) Cell { unsigned char data[N]; };
    using Pool = configmgr::Pages251<Cell>;
    Pool pool;
    std::vector<Cell*> rows;
    for (std::size_t i=0; i<3*Pool::count+1; ++i) {
        auto* value=::new(pool.get()) Cell;
        assert(reinterpret_cast<std::uintptr_t>(value)%alignof(Cell)==0);
        std::fill_n(value->data,N,static_cast<unsigned char>(i));
        rows.push_back(value);
    }
    assert(pool.index.size()==4);
    for (unsigned pass=0;pass<2;++pass)
        for (std::size_t i=pass;i<rows.size();i+=2) {
            for(auto v:rows[i]->data) assert(v==static_cast<unsigned char>(i));
            rows[i]->~Cell();
            pool.put(rows[i]);
        }
    assert(pool.index.empty());
}
int main() {
    checkSlots<1,1>();
    checkSlots<23,4>();
    checkSlots<47,8>();
    checkSlots<53,alignof(std::max_align_t)>();
    checkSlots<1999,8>();
    exercise();
    using Pair=std::pair<const int,Value>;
    using Map=std::map<int,Value,std::less<int>,configmgr::Compact251<Pair>>;
    Map a;
    a[3].id=3;
    Value* original=&a.at(3);
    for(int i=4;i<30000;++i)a[i].id=i;
    Map b=a;
    for(int i=4;i<30000;i+=2)a.erase(i);
    a.swap(b);
    assert(original==&b.at(3));
    for(const auto& [k,v]:b)assert(unsigned(k)==v.id);
    constexpr int threads=6;
    std::array<std::thread,threads> workers;
    std::array<std::vector<Value*>,threads> items;
    auto& arena=Arena::pool();
    for(unsigned i=0;i<threads;++i)workers[i]=std::thread([&,i] {
        for(unsigned k=0;k<12000;++k)
            items[i].push_back(::new(arena.get()) Value{i,{}});
        std::mt19937 rnd(i);
        std::shuffle(items[i].begin(),items[i].end(),rnd);
    });
    for(auto& thread:workers)thread.join();
    for(unsigned i=0;i<threads;++i)workers[i]=std::thread([&,i] {
        const auto j=(i+1)%threads;
        for(auto* p:items[j]){
            assert(p->id==j);
            p->~Value();
            arena.put(p);
        }
    });
    for(auto& thread:workers)thread.join();
    assert(arena.index.empty());
}
