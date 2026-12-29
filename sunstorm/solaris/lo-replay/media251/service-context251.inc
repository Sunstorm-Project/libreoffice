// SPDX-License-Identifier: MPL-2.0
    // A context entry owns its exact XML row, not a name to look up
    // again after an extension replaces it. Only the context retains
    // the ticket. No catalog -> factory -> manager ownership cycle.
    struct Ticket251 {
        Index index;
        Entry value;
        explicit Ticket251(Index i): index(i) {}
        Entry resolve(Data& data) {
            if (!value)
                value = data.catalog251->open(data, index);
            return value;
        }
    };
    using Pending251 = std::shared_ptr<Ticket251>;
    std::vector<std::weak_ptr<Ticket251>> pending251;
    bool mirrored251 = false;

    template<class F> void contexts251(F emit) {
        // Reuse the service chains to choose the first live singleton.
        // Alias keys are interned, including non-ASCII registrations.
        // Rows are append-only. Count even retired and shadowed rows so
        // later contexts reuse the same weak slot after a replacement.
        // Never retain a factory when its last context disappears.
        Index next = 0;
        for (Index i = 0; i < rows.size(); ++i) {
            if (!rows[i].hasSingleton) continue;
            const Index position = next++;
            if (rows[i].retired) continue;
            Pending251 owner;
            for (Index j = firstSlot(i)+1; j < count251(); ++j) {
                const auto child = record251(j);
                if (child.row() != i) break;
                if (child.kind() != Singleton) continue;
                auto name = text(child.name);
                auto cursor = chain(tail251(bucket(name)));
                bool first = true;
                while (cursor.current && cursor.current != j+1) {
                    const auto prior = cursor.take();
                    if (prior.kind() == Singleton && prior.name == child.name
                        && !rows[prior.row()].retired) { first = false; break; }
                }
                if (!first) continue;
                assert(cursor.current == j+1);
                if (!owner) {
                    if (position >= pending251.size())
                        pending251.resize(position + 1);
                    owner = pending251[position].lock();
                    if (!owner) {
                        owner = std::make_shared<Ticket251>(i);
                        pending251[position] = owner;
                    }
                    assert(owner->index == i);
                }
                emit(name, owner);
            }
        }
    }

    // Before replacing or dropping the catalog, let any surviving
    // context retain its original metadata. Never load a library here.
    void keep251(Data& data, Index index) {
        for (auto const& weak : pending251)
            if (auto ticket = weak.lock(); ticket && ticket->index == index)
                ticket->resolve(data);
    }
    void detach251(Data& data) {
        for (auto const& weak : pending251)
            if (auto ticket = weak.lock())
                ticket->resolve(data);
        decltype(pending251)().swap(pending251);
    }
    void mirror251(Data& data) {
        if (!mirrored251) singletons(data);
    }
