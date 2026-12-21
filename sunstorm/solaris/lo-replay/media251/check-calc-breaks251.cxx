// SPDX-License-Identifier: MPL-2.0
#include "calc-breaks251.hxx"
#include <cassert>
#include <cstdio>
#include <random>
#include <set>
#include <cstdlib>
#include <new>

static std::size_t allocations;
void* operator new(std::size_t size)
{
    ++allocations;
    if (auto p = std::malloc(size ? size : 1))
        return p;
    throw std::bad_alloc();
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, std::size_t) noexcept { std::free(p); }

template<class T> void check(T limit, T spacing)
{
    std::set<T> reference, copy;
    SstPageBreaks<T> test;
    auto verify = [&] {
        test.copyTo(copy);
        assert(copy == reference);
        std::size_t index = 0;
        T pos = test.first();
        for (T x : reference)
        {
            assert(pos == x && test.contains(x));
            pos = test.next(index, pos);
        }
        assert(pos == -1);
        assert(test.next(index, pos) == -1);
    };
    verify();
    auto before = allocations;
    for (int x = spacing; x <= limit; x += spacing)
        test.insert(x);
    assert(allocations == before);
    for (int x = spacing; x <= limit; x += spacing)
        reference.insert(x);
    verify();
    for (int x = 0; x <= limit; ++x)
        assert(test.contains(x) == bool(reference.count(x)));
    std::printf("%zu automatic breaks verified through %d\n", reference.size(), int(limit));
    // Recompute a subsection, introduce an irregular region, remove
    // an inclusive span crossing several runs, and exercise both edges.
    for (int x = 0; x <= limit; x += 29)
    {
        if (x % spacing != 0)
            test.erase(x);
    }
    verify();
    int start = limit / 4, end = limit / 2;
    test.erase(start, end);
    reference.erase(reference.lower_bound(start), reference.upper_bound(end));
    verify();
    for (int x = start; x <= end; x += 83)
    {
        test.insert(x);
        reference.insert(x);
    }
    verify();
    test.erase(0, end + 1);
    reference.erase(reference.begin(), reference.upper_bound(end + 1));
    test.insert(0);
    reference.insert(0);
    test.insert(limit);
    reference.insert(limit);
    verify();
    test.erase(0, limit);
    reference.clear();
    verify();
    std::mt19937 random(251);
    for (int k = 0; k < 40000; ++k)
    {
        T x = k % 41 == 0 ? limit : random() % 1024;
        T y = k % 53 == 0 ? 0 : random() % 1024;
        if (k % 7 == 0)
        {
            if (x > y)
                std::swap(x, y);
            test.erase(x, y);
            reference.erase(reference.lower_bound(x), reference.upper_bound(y));
        }
        else if (k % 3 == 0)
        {
            test.erase(x);
            reference.erase(x);
        }
        else
        {
            test.insert(x);
            reference.insert(x);
        }
        verify();
        assert(test.contains(y) == bool(reference.count(y)));
    }
}

int main()
{
    check<short>(16383, 7);
    check<int>(1048575, 49);
    check<short>(32767, 1);
}
