// SPDX-License-Identifier: MPL-2.0
#pragma once
#include <memory>
#include <utility>
#include <vector>

struct SotElement_Impl;

// The storage owns the elements. Only allocate a sequence when a name
// has several entries, e.g. after renaming over a pending deletion.
class StorageChildren251
{
    using Element = SotElement_Impl*;
    using Group = std::vector<Element>;
    Element single_ = nullptr;
    std::unique_ptr<Group> group_;

public:
    using iterator = Element const*;
    iterator begin() const noexcept { return group_ ? group_->data() : &single_; }
    iterator end() const noexcept
    {
        return begin() + (group_ ? group_->size() : (single_ != nullptr));
    }
    bool empty() const noexcept { return !single_ && !group_; }

    void push_back(Element item)
    {
        if (group_)
            group_->push_back(item);
        else if (single_)
        {
            auto pair = std::make_unique<Group>(2);
            (*pair)[0] = single_;
            (*pair)[1] = item;
            group_ = std::move(pair);
            single_ = nullptr;
        }
        else
            single_ = item;
    }

    iterator erase(iterator pos) noexcept
    {
        if (!group_)
        {
            single_ = nullptr;
            return end();
        }
        const auto index = pos - begin();
        group_->erase(group_->begin() + index);
        if (group_->size() == 1)
        {
            single_ = group_->front();
            group_.reset();
        }
        return begin() + index;
    }

    void remove(Element item) noexcept
    {
        for (auto it = begin(); it != end();)
            if (*it == item)
                it = erase(it);
            else
                ++it;
    }
};
