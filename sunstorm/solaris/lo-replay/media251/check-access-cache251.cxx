#include "access-cache251.hxx"
#include <algorithm>
#include <cassert>
#include <memory>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>
#include <cstdio>

struct Parent {
    static inline int live = 0;
    std::string name;
    int value = 0;
    explicit Parent(std::string const& key): name(key) { ++live; }
    ~Parent() { --live; }
};

template<std::size_t N> int exercise(int expected16=0, int expected32=0) {
    using Ref = std::shared_ptr<Parent>;
    sst251::AccessCache<std::string, Ref, N> cache;
    auto first = cache.leaf(std::string_view("alpha"));
    for (std::size_t length = 0; length <= 80; ++length) {
        std::string input(length, 'a');
        assert(cache.leaf(std::string_view(input)) == input);
        assert(cache.leaf(std::string_view(input)) == input);
    }
    assert(first == "alpha");
    std::vector<std::string> model;
    int misses = 0;
    auto resolve = [&](std::string const& key) {
        if (key == "missing")
            throw std::runtime_error("missing");
        ++misses;
        return std::make_shared<Parent>(key);
    };
    for (int i = 0; i < 10000; ++i) {
        Ref retired;
        if (i % 11 == 0) {
            try {
                cache.lookup(std::string_view("missing"), resolve, retired);
                assert(false);
            } catch (std::runtime_error const& e) {
                assert(std::string_view(e.what()) == "missing" && !retired);
            }
        }
        std::string name = i == 0 ? "" : std::to_string(i % 5 ? i % 7 : i % 73);
        const int before = misses;
        auto it = std::find(model.begin(), model.end(), name);
        bool hit = it != model.end();
        auto const& ref = cache.lookup(std::string_view(name), resolve, retired);
        assert(misses == before + !hit && ref->name == name);
        if (hit)
            model.erase(it);
        if (model.size() == N) {
            assert(retired && retired->name == model.back());
            assert(Parent::live == int(N)+1);
            retired.reset();
            model.pop_back();
        } else {
            assert(!retired);
        }
        model.insert(model.begin(), name);
        assert(Parent::live == int(model.size()));
        ref->value = i;
        auto const& again = cache.lookup(std::string_view(name), resolve, retired);
        assert(again->value == i && !retired && misses == before + !hit);
    }
    assert(cache.queries==20000 && cache.misses==static_cast<unsigned long>(misses));
    assert(cache.evictions==cache.misses-model.size());
    if constexpr (N>=64) {
        assert(cache.misses16==static_cast<unsigned long>(expected16));
        assert(cache.misses32==static_cast<unsigned long>(expected32));
    }
    std::printf("%zu slots, %d successful resolutions in 20000 reads\n", N, misses);
    return misses;
}

static void nested() {
    using Ref = std::shared_ptr<Parent>;
    sst251::AccessCache<std::string, Ref, 2> cache;
    auto create = [](const std::string& key) { return std::make_shared<Parent>(key); };
    Ref retired;
    auto resolve = [&](const std::string& key) {
        Ref dropped;
        cache.lookup(std::string_view("inner"), create, dropped)->value = 7;
        return create(key);
    };
    assert(cache.lookup(std::string_view("outer"), resolve, retired)->name == "outer");
    assert(!retired && cache.lookup(std::string_view("inner"), create, retired)->value == 7);
    auto same = [&](const std::string& key) {
        Ref dropped;
        cache.lookup(std::string_view(key), create, dropped)->value = 9;
        return create(key);
    };
    assert(cache.lookup(std::string_view("new"), same, retired)->value == 9);
    assert(retired && retired->name == "new" && cache.evictions == 1);
}

int main() {
    nested();
    assert(!Parent::live);
    exercise<1>();
    assert(!Parent::live);
    int shortRun = exercise<16>();
    assert(!Parent::live);
    int mediumRun = exercise<32>();
    assert(!Parent::live);
    exercise<64>(shortRun, mediumRun);
    assert(!Parent::live);
    exercise<256>(shortRun, mediumRun);
    assert(!Parent::live);
}
