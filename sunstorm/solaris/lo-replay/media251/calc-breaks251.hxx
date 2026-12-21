// SPDX-License-Identifier: MPL-2.0
#pragma once
#include <algorithm>
#include <cstddef>
#include <vector>

// Automatic Calc breaks arrive in ascending order. Keep a run of equally
// spaced positions as inclusive endpoints and a stride. Coordinates have
// already passed ScTable's validity checks (non-negative, signed).
template<class T> class SstPageBreaks
{
    struct Run
    {
        int first, last, step;
        explicit Run(T value) : first(value), last(value), step(1) {}
        bool contains(T x) const
        {
            return first <= x && x <= last && (x - first) % step == 0;
        }
    };
    // A uniform sheet needs no allocation. Use the same 32-bit fields
    // for columns and rows to preserve the original SPARC field sizes.
    Run single{-1};
    std::vector<Run> runs;

    void materialize()
    {
        runs.push_back(single);
        single = Run(-1);
    }

    auto locate(T x) const
    {
        return std::lower_bound(runs.begin(), runs.end(), x,
            [](const Run& r, T value) { return r.last < value; });
    }

    // Split just before the first position >= x. Arithmetic never forms
    // a coordinate beyond the run, including at the maximum column.
    std::size_t split(T x)
    {
        auto i = locate(x);
        auto pos = static_cast<std::size_t>(i - runs.begin());
        if (i == runs.end() || i->first >= x)
            return pos;
        Run right = *i;
        T leftEnd = i->first + ((x - i->first - 1) / i->step) * i->step;
        right.first = leftEnd + i->step;
        runs.insert(i + 1, right);
        runs[pos].last = leftEnd;
        return pos + 1;
    }

public:
    bool contains(T x) const
    {
        if (single.first >= 0)
            return single.contains(x);
        auto i = locate(x);
        return i != runs.end() && i->contains(x);
    }

    void insert(T x)
    {
        if (runs.empty() && single.first < 0)
        {
            single = Run(x);
            return;
        }
        auto& r = runs.empty() ? single : runs.back();
        if (x > r.last)
        {
            int delta = x - r.last;
            if (r.first == r.last || delta == r.step)
            {
                r.last = x;
                r.step = delta;
                return;
            }
            if (runs.empty())
                materialize();
            runs.emplace_back(x);
        }
        else if (!contains(x))
        {
            if (runs.empty())
                materialize();
            auto pos = split(x);
            runs.emplace(runs.begin() + pos, x);
        }
    }

    void erase(T first, T last)
    {
        if (first > last)
            return;
        if (runs.empty())
        {
            if (first > single.last || last < single.first)
                return;
            if (first <= single.first && last >= single.last)
            {
                single = Run(-1);
                return;
            }
            if (first == last && !single.contains(first))
                return;
            materialize();
        }
        if (first > runs.back().last)
            return;
        // Don't fragment a run when deleting an empty gap.
        auto i = locate(first);
        if (last < i->first)
            return;
        if (last < i->last && first > i->first
            && i->first + ((last - i->first) / i->step) * i->step < first)
            return;
        auto from = split(first);
        auto to = last >= runs.back().last ? runs.size() : split(last + 1);
        runs.erase(runs.begin() + from, runs.begin() + to);
        if (runs.size() == 1)
        {
            single = runs.front();
            runs.clear();
        }
        if (runs.empty() && runs.capacity() > 32)
            std::vector<Run>().swap(runs);
    }

    void erase(T x) { erase(x, x); }

    // The print iterator holds a run index and the last returned position.
    T first() const { return runs.empty() ? single.first : runs.front().first; }
    T next(std::size_t& index, T x) const
    {
        if (runs.empty())
            return x >= 0 && x < single.last ? x + single.step : -1;
        if (index >= runs.size())
            return -1;
        if (x < runs[index].last)
            return x + runs[index].step;
        return ++index == runs.size() ? -1 : runs[index].first;
    }

    template<class Set> void copyTo(Set& out) const
    {
        out.clear();
        std::size_t index = 0;
        for (T x = first(); x >= 0; x = next(index, x))
            out.insert(out.end(), x);
    }
};
