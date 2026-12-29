// SPDX-License-Identifier: MPL-2.0
// Exercise the exact directory with independently owned UTF-16 names.
// Keep the RTL zero-terminated comparison and force wraparound clusters.
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <deque>
#include <iostream>
#include <memory>
#include <random>
#include <string>
#include <unordered_map>
#include <vector>

using sal_Unicode = char16_t;
static bool collide;
static std::size_t comparisons;
static int rtl_ustr_compare(const char16_t* a, const char16_t* b) {
    assert(a != b);
    ++comparisons;
    while (*a && *a == *b) { ++a; ++b; }
    return int(*a) - int(*b);
}
struct Name { const char16_t* buffer; };
struct typelib_TypeDescriptionReference {
    std::u16string text;
    Name name;
    Name* pTypeName;
    explicit typelib_TypeDescriptionReference(std::u16string key)
        : text(std::move(key)), name{text.c_str()}, pTypeName(&name) {}
};
struct typelib_TypeDescription { int id; };
static void typelib_typedescription_release(typelib_TypeDescription*);
#define SST251_DIRECTORY_TEST
#include "type-directory251.inc"

namespace {
struct DirectoryCheck251 {
    static bool wraps(const char16_t* name) {
        return (WeakMap_Impl::hashName(name)&63)==61;
    }
    static unsigned verify(const WeakMap_Impl& index, std::size_t i) {
        auto* p = index.slots[i].value;
        const auto hash = index.hashName(p->pTypeName->buffer);
        const auto mask = index.slots.size()-1;
        assert(index.tags.size()==index.slots.size());
        assert((index.home(i,false)&mask)==(hash&mask));
        const auto next = mask*2+1;
        assert((index.home(i,true)&next)==(hash&next));
        assert(index.tags[i]==index.tag(hash,(i-hash)&mask));
        return hash;
    }
    static std::size_t storage(const WeakMap_Impl& index) {
        static_assert(sizeof(WeakMap_Impl::Slot)==sizeof(void*));
        return index.slots.capacity()*4 + index.tags.capacity()*sizeof(WeakMap_Impl::Tag);
    }
};
}

using Ref = typelib_TypeDescriptionReference;
static std::deque<int> pending;
static TypeDescriptionList_Impl* active;
static typelib_TypeDescription extra{-1};
static bool reenter;
static void typelib_typedescription_release(typelib_TypeDescription* p) {
    assert(!pending.empty() && pending.front() == p->id);
    pending.pop_front();
    if (reenter) {
        reenter = false;
        active->makeRoom();
        active->push_back(&extra);
        pending.push_back(extra.id);
    }
}

static void fifo() {
    TypeDescriptionList_Impl cache;
    active = &cache;
    std::vector<typelib_TypeDescription> items(5000);
    for (int i = 0; i != 5000; ++i) {
        reenter = i == 257 || i == 2048;
        cache.makeRoom();
        items[i].id = i;
        cache.push_back(&items[i]);
        pending.push_back(i);
        assert(pending.size() == (i < 256 ? unsigned(i+1) : 256U));
    }
    cache.clear();
    assert(pending.empty());
    cache.clear();
    active = nullptr;
}

static void exercise(unsigned count, unsigned steps) {
    WeakMap_Impl index;
    std::unordered_map<std::u16string, std::unique_ptr<Ref>> oracle;
    std::mt19937 random(251);
    auto key = [](unsigned n) {
        // Two code units with a constant polynomial sum force real
        // collisions in the production directory without a hash stub.
        if (collide)
            return std::u16string(u"collision") + char16_t(n+1) + char16_t(20000-129*n);
        return std::u16string(u"com.sun.star.\u03b1.") +
            char16_t(1+n/100) + char16_t(1+n%100);
    };
    auto verify = [&] {
        std::size_t seen = 0;
        unsigned firstHash = 0;
        for (const auto& slot : index.entries()) {
            auto p = slot.value;
            if (!p)
                continue;
            auto h = DirectoryCheck251::verify(index,&slot-index.entries().data());
            if (!seen)
                firstHash = h;
            else if (collide)
                assert(h == firstHash);
            assert(oracle.at(p->text).get() == p);
            assert(index.find(p->text.c_str()) == p);
            ++seen;
        }
        assert(seen == oracle.size() && seen == index.size());
    };
    for (unsigned i = 0; i < steps; ++i) {
        auto k = key(random()%count);
        auto it = oracle.find(k);
        Ref* prior = it == oracle.end() ? nullptr : it->second.get();
        assert(index.find(k.c_str()) == prior);
        if (random()%3) {
            auto entry = std::make_unique<Ref>(k);
            index.put(entry.get());
            if (prior)
                index.erase(prior->text.c_str(), prior);
            oracle[k] = std::move(entry);
            assert(index.find(k.c_str()) == oracle.at(k).get());
        } else {
            Ref stale(k);
            index.erase(k.c_str(), &stale);
            assert(index.find(k.c_str()) == prior);
            if (prior) {
                index.erase(k.c_str(), prior);
                oracle.erase(it);
                assert(!index.find(k.c_str()));
            }
        }
        if (!(i%1024))
            verify();
    }
    verify();
    for (auto const& [k, p] : oracle)
        index.erase(k.c_str(), p.get());
    oracle.clear();
    verify();
    Ref refill(u"second generation");
    index.put(&refill);
    assert(index.find(u"second generation") == &refill);
    index.erase(refill.name.buffer, &refill);
    verify();
    std::cout << steps << " updates, forced collisions " << collide << '\n';
}

// Force a single cluster across zero and beyond the distance field.
// Exercise deletion on both sides of the wrap and stale frees after
// replacement, comparing each successive directory with live names.
static void wraparound() {
    WeakMap_Impl index;
    std::vector<std::unique_ptr<Ref>> refs;
    for (unsigned n=1; refs.size()<45 && n<65536; ++n) {
        auto key = std::u16string(u"wrap.") + char16_t(n);
        if (!DirectoryCheck251::wraps(key.c_str()))
            continue;
        refs.push_back(std::make_unique<Ref>(key));
        index.put(refs.back().get());
    }
    assert(refs.size()==45 && index.entries().size()==64);
    for (unsigned n=0;n<45;++n) {
        auto& old = refs[(n*17)%45];
        auto next = std::make_unique<Ref>(old->text);
        index.put(next.get());
        index.erase(old->name.buffer,old.get());
        assert(index.find(next->name.buffer)==next.get());
        index.erase(next->name.buffer,next.get());
        assert(!index.find(old->name.buffer));
        old.reset();
        assert(index.size()==44-n);
        for (auto& ref:refs)
            if (ref)
                assert(index.find(ref->name.buffer)==ref.get());
        for (std::size_t i=0;i<index.entries().size();++i)
            if (index.entries()[i].value)
                DirectoryCheck251::verify(index,i);
    }
}

static void actualNames() {
    std::vector<std::unique_ptr<Ref>> names;
    WeakMap_Impl index;
    std::string key;
    while (std::getline(std::cin, key)) {
        assert(!key.empty());
        names.emplace_back(std::make_unique<Ref>(std::u16string(key.begin(), key.end())));
        index.put(names.back().get());
        if (names.size()==1151 || names.size()==1536 || names.size()==1537 || names.size()==4315) {
            const auto n=index.entries().size();
            assert(DirectoryCheck251::storage(index)==6*n);
            std::cout << names.size() << " entries, SPARC vector payload " << n*8
                      << " -> " << DirectoryCheck251::storage(index) << " bytes\n";
            for (std::size_t i=0; i<n; ++i)
                if (index.entries()[i].value)
                    DirectoryCheck251::verify(index,i);
        }
    }
    assert(!names.empty() && index.size() == names.size());
    comparisons = 0;
    for (auto const& p : names)
        assert(index.find(p->text.c_str()) == p.get());
    std::cout << names.size() << " UNO names, " << comparisons << " successful probe comparisons, "
              << index.entries().size() << " slots\n";
    comparisons = 0;
    for (auto const& p : names) {
        auto copy = p->text;
        assert(index.find(copy.c_str()) == p.get());
    }
    assert(comparisons >= names.size());
    comparisons = 0;
    for (auto const& p : names)
        assert(!index.find((p->text + u"_missing").c_str()));
    std::cout << comparisons << " unsuccessful probe comparisons\n";
    comparisons = 0;
    for (auto const& p : names)
        index.erase(p->text.c_str(), p.get());
    assert(index.size() == 0 && comparisons == 0);
}

int main() {
    actualNames();
    wraparound();
    comparisons = 0;
    exercise(6000, 120000);
    std::cout << comparisons << " comparisons in churn test\n";
    collide = true;
    exercise(129, 10000);
    fifo();
    std::cout << "5000 FIFO insertions and reentrant releases passed\n";
}
