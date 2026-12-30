// SPDX-License-Identifier: MPL-2.0
    // Only exact stock, absolute addresses qualify. The XML still supplies
    // every registration in order. No XML span escapes handleComponent.
    static std::string_view library251(Index i) {
        auto p = originBytes251 + originOffsets251[i];
        return {reinterpret_cast<const char*>(p+1),*p};
    }
    static std::string_view directory251(Index i) {
        return i < ureCount251 ? "vnd.sun.star.expand:$URE_INTERNAL_LIB_DIR/"
                              : "vnd.sun.star.expand:$LO_LIB_DIR/";
    }
    Index candidate251(std::string_view value) const {
        const Index i = components.size();
        if (i >= sizeof(originOffsets251)/sizeof(originOffsets251[0])) return 0;
        auto dir = directory251(i);
        if (!value.starts_with(dir)) return 0;
        value.remove_prefix(dir.size());
        return !value.empty() && value == library251(i) ? i+1 : 0;
    }
    static OUString address251(Index i) {
        auto d = directory251(i), n = library251(i);
        return OUString(d.data(),d.size(),RTL_TEXTENCODING_ASCII_US)
             + OUString(n.data(),n.size(),RTL_TEXTENCODING_ASCII_US);
    }
    static Implementation::Origin registration251(Index i, OUString const& file);
    // Consecutive implementations share one origin. A nonempty pending
    // URL owns the registry identity until the first provider is opened.
    struct Component {
        mutable Implementation::Origin origin;
        Index end;
        mutable OUString pending;
        OUString const& file() const {
            return pending.isEmpty() ? origin->rdbFile : pending;
        }
    };
    std::vector<Component> components;
    Implementation::Origin const& originFor(Index index) const {
        auto it = std::upper_bound(components.begin(), components.end(), index,
            [](Index i, Component const& component) { return i < component.end; });
        assert(it != components.end());
        if (!it->pending.isEmpty()) {
            // A provider split can leave many disjoint runs of the same
            // library. Share one URI and successful module handle across
            // these runs, leaving implementations, factories and IDs alone.
            // Only validated, local, gcc3 shared-library rows have pending
            // URLs. Explicit overrides and alien contexts have none.
            const auto pos = static_cast<Index>(it-components.begin());
            auto origin = registration251(pos, it->pending);
            for (Index j = originPeer251[pos]; j != pos; j = originPeer251[j]) {
                if (j < components.size() && components[j].pending == it->pending) {
                    components[j].origin = origin;
                    components[j].pending = OUString();
                }
            }
            it->origin = std::move(origin);
            it->pending = OUString();
        }
        return it->origin;
    }
#if defined(SPARC)
    static_assert(sizeof(Component) == 12);
#endif
