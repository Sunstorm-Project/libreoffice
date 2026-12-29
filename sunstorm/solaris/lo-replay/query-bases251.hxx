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
// end of a directory chain. A root-only list needs no separate storage.
namespace sst_query251 {

template<class Name, class Offset, class Provider, class Hash = std::hash<Name>> class Bases
{
    using Index = std::size_t;
    struct Active { Name const& name; Active const* previous; };
    struct Row {
        Name name;
        Index next;
        Offset width;
        Index end;
    };
    Provider provider;
    std::mutex mutex;
    std::deque<Row> rows;
    std::vector<Index> buckets;
    std::vector<Index> parents;

    Index find(Name const& name, Index hash) const {
        if (!buckets.empty())
            for (auto i = buckets[hash & (buckets.size()-1)]; i; i = rows[i-1].next)
                if (rows[i-1].name == name)
                    return i;
        return 0;
    }

    // The caller holds the mutex. Complete all allocations and potentially
    // throwing name operations before changing any published link.
    void grow() {
        std::vector<Index> heads(buckets.empty() ? 16 : buckets.size()*2);
        std::vector<Index> slots;
        slots.reserve(rows.size());
        for (auto const& row : rows)
            slots.push_back(Hash{}(row.name) & (heads.size()-1));
        for (Index i = 0; i < rows.size(); ++i) {
            auto& head = heads[slots[i]];
            rows[i].next = head;
            head = i+1;
        }
        buckets.swap(heads);
    }

    // Provider calls can enter the graph again. Keep only integer row
    // numbers across those calls and check for concurrent publication.
    Index describe(Name const& name, Active const* active)
    {
        auto hash = Hash{}(name);
        {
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
        if (bases.size() > 1)
            multiple.reserve(bases.size()+1);
        for (auto const& base : bases) {
            auto id = provider.root(base) ? 0 : describe(base, &frame);
            if (bases.size() == 1)
                first = id;
            else
                multiple.push_back(id);
        }
        std::unique_lock guard(mutex);
        if (auto id = find(name, hash))
            return id;
        Offset width = first ? rows[first-1].width : 1;
        if (!multiple.empty()) {
            width = 0;
            for (auto id : multiple) {
                Offset span = id ? rows[id-1].width : 1;
                if (span > std::numeric_limits<Offset>::max() - width) {
                    guard.unlock();
                    provider.invalid(name);
                }
                width += span;
            }
        }
        if (rows.size() == buckets.size())
            grow();
        auto& head = buckets[hash & (buckets.size()-1)];
        rows.push_back({name, head, width, parents.size()});
        try {
            if (first)
                parents.push_back(first);
            else if (!multiple.empty()) {
                // One additional word per branch remembers the last absent
                // target. A shared diamond must not expand exponentially.
                multiple.push_back(0);
                parents.insert(parents.end(), multiple.begin(), multiple.end());
            }
        } catch (...) {
            rows.pop_back();
            throw;
        }
        rows.back().end = parents.size();
        return head = rows.size();
    }

    // Parents precede their children. Tail-walk single inheritance. A
    // branch includes every vtable span, even in a diamond. Negative
    // results stay valid because an existing row's parents never change.
    bool walk(Index id, Index wanted, Offset& slot) {
        while (id > wanted) {
            auto begin = id > 1 ? rows[id-2].end : 0;
            auto end = rows[id-1].end;
            if (begin == end)
                return false;
            if (end == begin+1) {
                id = parents[begin];
                if (id == wanted)
                    return true;
                continue;
            }
            auto& miss = parents[end-1];
            if (miss == wanted)
                return false;
            for (auto i = begin; i != end-1; ++i) {
                auto base = parents[i];
                if (base == wanted)
                    return true;
                Offset pos = slot;
                if (base > wanted && walk(base, wanted, pos)) {
                    slot = pos;
                    return true;
                }
                if (i+2 != end)
                    slot += base ? rows[base-1].width : 1;
            }
            miss = wanted;
            break;
        }
        return false;
    }

public:
    explicit Bases(Provider p): provider(std::move(p)) {}

    bool lookup(Name const& top, Name const& wanted, Offset& offset)
    {
        const auto hash = Hash{}(top);
        std::unique_lock guard(mutex);
        auto id = find(top, hash);
        if (!id) {
            guard.unlock();
            id = describe(top, nullptr);
            guard.lock();
        }
        if (rows[id-1].end == (id > 1 ? rows[id-2].end : 0))
            return false;
        auto target = find(wanted, Hash{}(wanted));
        Offset slot = 0;
        if (!target || !walk(id, target, slot))
            return false;
        constexpr Offset step = sizeof(void*);
        if (slot > std::numeric_limits<Offset>::max() / step
            || offset > std::numeric_limits<Offset>::max() - slot * step) {
            guard.unlock();
            provider.invalid(top);
        }
        offset += slot * step;
        return true;
    }
};

} // namespace sst_query251
