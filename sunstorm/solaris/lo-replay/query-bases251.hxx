// SPDX-License-Identifier: MPL-2.0
#pragma once

#include <algorithm>
#include <limits>
#include <map>
#include <memory>
#include <mutex>
#include <utility>
#include <vector>

// One record per queried interface and its mandatory bases. Method metadata
// stays with the regular type-description provider. Published rows never move.
namespace sst_query251 {

template<class Name, class Offset, class Provider> class Bases
{
    // Published map nodes live as long as the graph. A child edge points
    // to its canonical key, never the temporary string from the reader.
    struct Target { Name const* name = nullptr; Offset slot = 0; };
    struct Active { Name const& name; Active const* previous; };
    struct Row {
        Offset width = 1;
        Target first;
        std::unique_ptr<Target[]> tail;

        template<class F> bool visit(F f) const {
            if (first.name && f(first)) return true;
            if (tail)
                for (auto p = tail.get(); p->name; ++p)
                    if (f(*p)) return true;
            return false;
        }
    };
    Provider provider;
    std::mutex mutex;
    using Directory = std::map<Name, Row>;
    Directory rows;

    // Do not take the cache lock across registry access. Concurrent first
    // users can build the same row, but only a complete row is published.
    typename Directory::value_type const& describe(Name const& name, Active const* active)
    {
        {
            std::scoped_lock guard(mutex);
            auto it = rows.find(name);
            if (it != rows.end())
                return *it;
        }
        for (auto p = active; p; p = p->previous)
            if (p->name == name)
                provider.invalid(name);
        Active frame{name, active};
        Row row;
        std::vector<Target> rest;
        auto append = [&](Target target) {
            if (!row.first.name)
                row.first = target;
            else
                rest.push_back(target);
        };
        Offset width = 0;
        for (auto const& base : provider.bases(name)) {
            // Each occurrence contributes its complete vtable span, even
            // when several paths in a diamond lead to the same ancestor.
            if (provider.root(base)) {
                if (width == std::numeric_limits<Offset>::max())
                    provider.invalid(name);
                ++width;
                continue;
            }
            auto const& entry = describe(base, &frame);
            Row const& child = entry.second;
            if (child.width > std::numeric_limits<Offset>::max() - width)
                provider.invalid(name);
            append({&entry.first, width});
            child.visit([&](Target const& target) {
                append({target.name, Offset(width + target.slot)});
                return false;
            });
            width += child.width;
        }
        if (width)
            row.width = width;
        if (!rest.empty()) {
            row.tail = std::make_unique<Target[]>(rest.size()+1);
            std::copy(rest.begin(), rest.end(), row.tail.get());
        }
        std::scoped_lock guard(mutex);
        return *rows.try_emplace(name, std::move(row)).first;
    }

public:
    explicit Bases(Provider p): provider(std::move(p)) {}

    bool lookup(Name const& top, Name const& wanted, Offset& offset)
    {
        auto const& row = describe(top, nullptr).second;
        return row.visit([&](Target const& entry) {
            if (*entry.name == wanted) {
                constexpr Offset step = sizeof(void*);
                if (entry.slot > std::numeric_limits<Offset>::max() / step
                    || offset > std::numeric_limits<Offset>::max() - entry.slot * step)
                    provider.invalid(top);
                offset += entry.slot * step;
                return true;
            }
            return false;
        });
    }
};

} // namespace sst_query251
