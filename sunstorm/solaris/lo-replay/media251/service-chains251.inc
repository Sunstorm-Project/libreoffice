// SPDX-License-Identifier: MPL-2.0
    // Each bucket points at the newest slot. Its next link is the oldest.
    // Appending preserves XML priority, even after a lookup or retirement.
    // A cursor visits the oldest first and stops after the recorded tail.
    struct Chain {
        const Catalog251& catalog;
        Index tail, current;
        Slot take() {
            Slot s = catalog.slot(current-1);
            current = current == tail ? 0 : s.next;
            return s;
        }
    };
    Chain chain(Index tail) const {
        return {*this, tail, tail ? slot(tail-1).next : 0};
    }
    // Counts XML service spellings, not implementations or singletons.
    // After any retirement the live chain defines the count instead.
    Index serviceNames251 = 0;
    bool append(std::u16string_view name, Kind kind, unsigned prepared = 1024) {
        const auto b = prepared < 1024 ? prepared : bucket(name);
        const Index tail = tails.get(b);
        Name key = Index(-1);
        bool newService = kind == Service && !removed;
        const Index next = slots.size()+1;
        const Index first = tail ? slot(tail-1).next : next;
        // Try the latest spelling first. Several services often share it.
        for (Index i = tail; i;) {
            auto s = slot(i-1);
            // Registration interns exact spellings. Once found, a key
            // comparison suffices for other owners in the same chain.
            if (key == Index(-1) ? equal(s.name, name) : key == s.name) {
                if (kind == Named && s.kind() == Named && !rows[s.row()].retired)
                    return false;
                key = s.name;
                if (s.kind() == Service)
                    newService = false;
                if (kind != Named && !newService)
                    break;
            }
            if (s.next == tail) break;
            i = s.next;
        }
        if (key == Index(-1)) key = save(name, b);
        // Prepare any wide cells before publishing either link. A vector
        // reallocation must never leave a pointer into the old storage.
        tails.prepare(next);
        Cell previous{};
        if (tail && slots[tail-1].owner != 3) {
            auto c = slots[tail-1];
            previous = cell(c.key, c.owner, next);
        }
        slots.push_back(cell(key, ((rows.size()-1) << 2) | Index(kind), first));
        if (tail) {
            auto& c = slots[tail-1];
            if (c.owner == 3) extended[c.extension()].next = next;
            else c = previous;
        }
        tails.set(b, next);
        if (newService)
            ++serviceNames251;
        if (kind == Singleton)
            rows.back().hasSingleton = true;
        return true;
    }

    // Slot owners increase in XML order. Large extension registries can
    // recover the first slot without widening every ordinary record.
    Index firstSlot(Index index) const {
        Index lo = rows[index].first;
        if (lo < 65535) return lo;
        Index hi = slots.size();
        while (lo < hi) {
            Index mid = lo + (hi-lo)/2;
            if (slot(mid).row() < index) lo = mid+1;
            else hi = mid;
        }
        assert(lo < slots.size() && slot(lo).row() == index && slot(lo).kind() == Named);
        return lo;
    }
