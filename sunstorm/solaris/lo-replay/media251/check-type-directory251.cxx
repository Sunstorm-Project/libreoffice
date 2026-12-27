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
#include "type-directory251.inc"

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
            if (!seen)
                firstHash = slot.hash;
            else if (collide)
                assert(slot.hash == firstHash);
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

static void actualNames() {
    std::vector<std::unique_ptr<Ref>> names;
    WeakMap_Impl index;
    std::string key;
    while (std::getline(std::cin, key)) {
        assert(!key.empty());
        names.emplace_back(std::make_unique<Ref>(std::u16string(key.begin(), key.end())));
        index.put(names.back().get());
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
    comparisons = 0;
    exercise(6000, 120000);
    std::cout << comparisons << " comparisons in churn test\n";
    collide = true;
    exercise(129, 10000);
    fifo();
    std::cout << "5000 FIFO insertions and reentrant releases passed\n";
}
