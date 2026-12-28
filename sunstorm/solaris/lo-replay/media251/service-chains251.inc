// SPDX-License-Identifier: MPL-2.0
    // Each bucket points at the newest slot. Its next link is the oldest.
    // Appending preserves XML priority, even after a lookup or retirement.
    // A cursor visits the oldest first and stops after the recorded tail.
    struct Chain {
        const Catalog251& catalog;
        Index tail, current;
        Slot take() {
            Slot s = catalog.record251(current-1);
            current = current == tail ? 0 : s.next;
            return s;
        }
    };
    Chain chain(Index tail) const {
        if (!tail) return {*this, 0, 0};
        if (shared251 == limit251)
            return {*this, tail, Index(installed251[tail-1].next & 0x3fff)};
        return {*this, tail, slot(tail-1).next};
    }
    // Counts XML service spellings, not implementations or singletons.
    // After any retirement the live chain defines the count instead.
    Index serviceNames251 = 0;
    // Only the parser advances this prefix. Match while the XML span is
    // valid, then publish after checking for duplicate or invalid attributes.
    bool expected251(Kind kind) const {
        return slots.empty() && shared251 < limit251 && !removed
            && installed251[shared251].owner == (((rows.size()-1) << 2) | Index(kind));
    }
    bool matchesAlias251(Kind kind, const char* name, sal_Int32 length) const {
        if (length <= 0 || !expected251(kind)) return false;
        const Index key = installed251[shared251].key;
        const Index base = prefixes[bytes[key]];
        const sal_Int32 n = base ? bytes[base-1] : 0;
        const sal_Int32 m = bytes[key+1];
        // Both dictionary parts are ASCII. An exact match also proves UTF-8.
        return length == n+m
            && !std::char_traits<char>::compare(name+n, reinterpret_cast<const char*>(bytes+key+2), m)
            && !std::char_traits<char>::compare(name, reinterpret_cast<const char*>(bytes+base), n);
    }
    void publish251(Kind kind, Index length) {
        const auto flags = installed251[shared251++].next;
        if (flags & 0x8000) asciiBytes += length;
        if (flags & 0x4000) ++serviceNames251;
        if (kind == Singleton) rows.back().hasSingleton = true;
    }
    bool append(std::u16string_view name, Kind kind) {
        if (expected251(kind) && equal(installed251[shared251].key, name)) {
            publish251(kind, name.size());
            return true;
        }
        const Index owner = ((rows.size()-1) << 2) | Index(kind);
        const auto b = bucket(name);
        const Index tail = tail251(b);
        Name key = Index(-1);
        bool newService = kind == Service && !removed;
        const Index next = count251()+1;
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
        // Rejected duplicates leave the shared records intact. A genuine
        // insertion can change a predecessor link in any earlier bucket.
        detach251();
        if (key == Index(-1)) key = save(name, b);
        // Prepare any wide cells before publishing either link. A vector
        // reallocation must never leave a pointer into the old storage.
        tails.prepare(next);
        Cell previous{};
        if (tail && slots[tail-1].owner != 3) {
            auto c = slots[tail-1];
            previous = cell(c.key, c.owner, next);
        }
        slots.push_back(cell(key, owner, first));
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
