// SPDX-License-Identifier: MPL-2.0
#pragma once
#include "compact251.hxx"
#include <cassert>
#include <iterator>
#include <utility>

namespace configmgr {

// The XML parsers and provider callbacks can keep a value reference or
// cursor while populating a sibling. Move pointers only, never live values.
// The private registry transfers whole maps only before publication.
template<class Key, class Value, class Less>
class MemberDirectory251 {
public:
    using value_type = std::pair<const Key, Value>;
    using difference_type = std::ptrdiff_t;
private:
    using Item = value_type;
    using Pool = Compact251<Item>;
    std::vector<Item*, Compact251<Item*>> rows;

    static void release(Item* p) noexcept {
        p->~Item();
        Pool().deallocate(p,1);
    }
    size_t lower(const Key& key) const {
        return std::lower_bound(rows.begin(),rows.end(),key,
            [](const Item* entry,const Key& k){return Less{}(entry->first,k);})-rows.begin();
    }
    bool matches(size_t i,const Key& key) const {
        return i < rows.size() && !Less{}(key,rows[i]->first);
    }
    Item* add(size_t i,const Item& value) {
        Pool pool;
        Item* p = pool.allocate(1);
        try {
            ::new(static_cast<void*>(p)) Item(value);
        } catch (...) {
            pool.deallocate(p,1);
            throw;
        }
        try {
            rows.insert(rows.begin()+i,p);
        } catch (...) {
            release(p);
            throw;
        }
        return p;
    }
public:
    class iterator {
        friend class MemberDirectory251;
        MemberDirectory251* owner = nullptr;
        Item* item = nullptr;
        size_t slot = 0;
        iterator(MemberDirectory251* dir,size_t i): owner(dir) { position(i); }
        void position(size_t i) {
            slot = i;
            item = i == owner->rows.size() ? nullptr : owner->rows[i];
        }
        size_t index() const {
            if (!item) return owner->rows.size();
            if (slot < owner->rows.size() && owner->rows[slot] == item) return slot;
            // A sibling was inserted or erased since the previous step.
            size_t i = owner->lower(item->first);
            assert(i < owner->rows.size() && owner->rows[i] == item);
            return i;
        }
    public:
        iterator() = default;
        bool operator==(const iterator& r) const {return item==r.item && owner==r.owner;}
        bool operator!=(const iterator& r) const {return !(*this==r);}
        Item& operator*() const {return *item;}
        Item* operator->() const {return item;}
        iterator& operator++() {position(index()+1); return *this;}
        iterator& operator--() {position(index()-1); return *this;}
    };

    MemberDirectory251() = default;
    MemberDirectory251(const MemberDirectory251& src): MemberDirectory251() {
        rows.reserve(src.rows.size());
        for (auto* e : src.rows) add(rows.size(),*e);
    }
    MemberDirectory251& operator=(const MemberDirectory251&) = delete;
    ~MemberDirectory251() {for (auto* p : rows) release(p);}
    void swap(MemberDirectory251& other) noexcept { rows.swap(other.rows); }
    bool empty() const {return rows.empty();}
    iterator begin() {return iterator(this,0);}
    iterator end() {return iterator(this,rows.size());}
    iterator find(const Key& key) {
        size_t i = lower(key);
        return matches(i,key) ? iterator(this,i) : end();
    }
    std::pair<iterator,bool> insert(const Item& value) {
        size_t i = lower(value.first);
        bool added = !matches(i,value.first);
        if (added) add(i,value);
        return {iterator(this,i),added};
    }
    Value& operator[](const Key& key) {
        size_t i = lower(key);
        return (matches(i,key) ? rows[i] : add(i,Item(key,Value{})))->second;
    }
    void erase(iterator it) {
        assert(it.owner==this && it.item);
        rows.erase(rows.begin()+it.index());
        release(it.item);
        if (rows.empty()) decltype(rows)().swap(rows);
    }
    void erase(const Key& key) {
        auto it=find(key);
        if (it!=end()) erase(it);
    }
};
}
