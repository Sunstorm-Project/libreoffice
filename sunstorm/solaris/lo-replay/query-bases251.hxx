// SPDX-License-Identifier: MPL-2.0
#pragma once

#include <algorithm>
#include <limits>
#include <map>
#include <mutex>
#include <utility>
#include <vector>

// One record per queried interface and its mandatory bases. Method metadata
// stays with the regular type-description provider. Published rows never move.
namespace sst_query251 {

template<class Name, class Offset, class Provider> class Bases
{
    struct Target { Name name; Offset slot; };
    struct Row {
        Offset width = 1;
        std::vector<Target> targets;
    };
    Provider provider;
    std::mutex mutex;
    std::map<Name, Row> rows;

    // Do not take the cache lock across registry access. Concurrent first
    // users can build the same row, but only a complete row is published.
    Row const& describe(Name const& name, std::vector<Name>& active)
    {
        {
            std::scoped_lock guard(mutex);
            auto it = rows.find(name);
            if (it != rows.end())
                return it->second;
        }
        if (std::find(active.begin(), active.end(), name) != active.end())
            provider.invalid(name);
        active.push_back(name);
        Row row;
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
            Row const& child = describe(base, active);
            if (child.width > std::numeric_limits<Offset>::max() - width)
                provider.invalid(name);
            row.targets.push_back({base, width});
            for (auto const& target : child.targets)
                row.targets.push_back({target.name, Offset(width + target.slot)});
            width += child.width;
        }
        if (width)
            row.width = width;
        active.pop_back();
        std::scoped_lock guard(mutex);
        return rows.try_emplace(name, std::move(row)).first->second;
    }

public:
    explicit Bases(Provider p): provider(std::move(p)) {}

    bool lookup(Name const& top, Name const& wanted, Offset& offset)
    {
        std::vector<Name> active;
        auto const& row = describe(top, active);
        for (auto const& entry : row.targets)
            if (entry.name == wanted) {
                constexpr Offset step = sizeof(void*);
                if (entry.slot > std::numeric_limits<Offset>::max() / step
                    || offset > std::numeric_limits<Offset>::max() - entry.slot * step)
                    provider.invalid(top);
                offset += entry.slot * step;
                return true;
            }
        return false;
    }
};

} // namespace sst_query251
