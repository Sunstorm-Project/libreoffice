// Compile against both versions of compact251.hxx in separate directories.
#include "compact251.hxx"
#include <algorithm>
#include <array>
#include <cassert>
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

int main() {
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
