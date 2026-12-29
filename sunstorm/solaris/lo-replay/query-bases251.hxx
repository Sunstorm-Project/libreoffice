// SPDX-License-Identifier: MPL-2.0
#pragma once

#include <functional>
#include <deque>
#include <limits>
#include <mutex>
#include <utility>
#include <vector>

// Keep only the direct mandatory parents. Row numbers start at one and
// survive vector growth. Zero denotes XInterface in a parent list and the
// end of a directory chain. Only multiple inheritance needs a side table.
namespace sst_query251 {

template<class Name, class Offset, class Provider, class Hash = std::hash<Name>> class Bases
{
    using Index = std::size_t;
    struct Active { Name const& name; Active const* previous; };
    struct Row {
        Name name;
        Index next;
        // A fourth word keeps deque access shift-based on 32-bit SPARC.
        Index hash;
        Index parent; // zero, a preceding row, or a tagged branch offset
    };
    // Both containers store more than one byte per element. Their
    // allocated objects cannot have an index with the high bit set.
    static constexpr Index branch = Index(1) << (std::numeric_limits<Index>::digits-1);
    Provider provider;
    std::mutex mutex;
    std::deque<Row> rows;
    std::vector<Index> buckets;
    // Only multiple parents need a width, a cached miss and an ordered
    // list. Record [width, miss, count, parents...] as one allocation.
    static_assert(sizeof(Offset) <= sizeof(Index));
    std::vector<Index> branches;

    Offset span(Index id) const {
        while (id) {
            auto link = rows[id-1].parent;
            if (link & branch)
                return static_cast<Offset>(branches[link ^ branch]);
            id = link;
        }
        return 1;
    }

    Index find(Name const& name, Index hash) const {
        if (!buckets.empty())
            for (auto i = buckets[hash & (buckets.size()-1)]; i; i = rows[i-1].next)
                if (rows[i-1].hash == hash && rows[i-1].name == name)
                    return i;
        return 0;
    }

    // The caller holds the mutex. Complete all allocations and potentially
    // throwing name operations before changing any published link.
    void grow() {
        std::vector<Index> heads(buckets.empty() ? 16 : buckets.size()*2);
        for (Index i = 0; i < rows.size(); ++i) {
            auto& row = rows[i];
            auto& head = heads[row.hash & (heads.size()-1)];
            row.next = head;
            head = i+1;
        }
        buckets.swap(heads);
    }

    // Provider calls can enter the graph again. Keep only integer row
    // numbers across those calls and check for concurrent publication.
    Index describe(Name const& name, Index hash, Active const* active)
    {
        // lookupRun has already checked the top-level name. Recursive
        // queries can encounter an existing parent from any other path.
        if (active) {
            std::scoped_lock guard(mutex);
            if (auto id = find(name, hash))
                return id;
        }
        for (auto p = active; p; p = p->previous)
            if (p->name == name)
                provider.invalid(name);
        Active frame{name, active};
        auto bases = provider.bases(name);
        Index first = 0;
        std::vector<Index> multiple;
        if (bases.size() > 1) {
            multiple.reserve(bases.size()+3);
            multiple.resize(3);
            multiple[2] = bases.size();
        }
        for (auto const& base : bases) {
            auto id = provider.root(base) ? 0 : describe(base, Hash{}(base), &frame);
            if (bases.size() == 1)
                first = id;
            else
                multiple.push_back(id);
        }
        std::unique_lock guard(mutex);
        if (auto id = find(name, hash))
            return id;
        if (!multiple.empty()) {
            Offset width = 0;
            for (Index i = 3; i < multiple.size(); ++i) {
                Offset slots = span(multiple[i]);
                if (slots > std::numeric_limits<Offset>::max() - width) {
                    guard.unlock();
                    provider.invalid(name);
                }
                width += slots;
            }
            multiple[0] = width;
        }
        if (rows.size() == buckets.size())
            grow();
        auto& head = buckets[hash & (buckets.size()-1)];
        rows.push_back({name, head, hash, first});
        if (!multiple.empty()) {
            rows.back().parent = branch | branches.size();
            try {
                branches.insert(branches.end(), multiple.begin(), multiple.end());
            } catch (...) {
                rows.pop_back();
                throw;
            }
        }
        return head = rows.size();
    }

    // Parents precede their children. Tail-walk single inheritance. A
    // branch includes every vtable span, even in a diamond. Negative
    // results stay valid because an existing row's parents never change.
    bool walk(Index id, Index wanted, Offset& slot) {
        while (id > wanted) {
            auto link = rows[id-1].parent;
            if (!(link & branch)) {
                id = link;
                if (id == wanted)
                    return true;
                continue;
            }
            auto index = link ^ branch;
            auto& miss = branches[index+1];
            auto begin = index+3;
            auto end = begin+branches[index+2];
            if (miss == wanted)
                return false;
            for (auto i = begin; i != end; ++i) {
                auto base = branches[i];
                if (base == wanted)
                    return true;
                Offset pos = slot;
                if (base > wanted && walk(base, wanted, pos)) {
                    slot = pos;
                    return true;
                }
                if (i+1 != end)
                    slot += span(base);
            }
            miss = wanted;
            break;
        }
        return false;
    }

public:
    explicit Bases(Provider p): provider(std::move(p)) {}

    // Scan one uninterrupted run of local entries. read() only borrows
    // immutable type names and offsets. A null name transfers that entry
    // back to the registered type walk. No provider runs under this lock.
    // Leave the cursor at the last consumed entry for the caller's loop.
    template<class Result, class Cursor, class Read>
    Result lookupRun(Cursor& cursor, Cursor count, Name const& wanted,
                     Offset& offset, Read read)
    {
        std::unique_lock guard(mutex);
        Index target = 0;
        bool resolved = false;
        for (;;) {
            Offset start = 0;
            auto const* top = read(cursor, start);
            if (!top)
                return Result::Registered;
            auto hash = Hash{}(*top);
            auto id = find(*top, hash);
            const bool cold = !id;
            if (cold) {
                guard.unlock();
                id = describe(*top, hash, nullptr);
                guard.lock();
                // describe may have published the requested parent.
                resolved = false;
            }
            if (rows[id-1].parent) {
                if (!resolved) {
                    target = find(wanted, Hash{}(wanted));
                    resolved = true;
                }
                Offset slot = 0;
                if (target && walk(id, target, slot)) {
                    constexpr Offset step = sizeof(void*);
                    if (slot > std::numeric_limits<Offset>::max() / step
                        || start > std::numeric_limits<Offset>::max() - slot * step) {
                        guard.unlock();
                        provider.invalid(*top);
                    }
                    offset = start + slot * step;
                    return Result::Found;
                }
            }
            // Provider calls may re-enter registration. Reselect the
            // manager before inspecting the following entry.
            if (cold || cursor + 1 == count)
                return Result::Absent;
            ++cursor;
        }
    }

    bool lookup(Name const& top, Name const& wanted, Offset& offset)
    {
        enum class One { Registered, Absent, Found };
        int cursor = 0;
        return lookupRun<One>(cursor, 1, wanted, offset, [&](int, Offset& start) {
            start = offset;
            return &top;
        }) == One::Found;
    }
};

} // namespace sst_query251
