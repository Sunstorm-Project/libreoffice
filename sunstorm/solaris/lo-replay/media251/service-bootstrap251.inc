// SPDX-License-Identifier: MPL-2.0
    // A recipe is a spelling check, never permission to register a provider.
    // Low 13 bits select a constructor, then single-instance, attribute
    // order and end-of-component. Slot order comes from installed251.
    static constexpr unsigned short recipes251[] = {
        @ROWS@
    };
    struct Limit251 { Index length, implementations, links, groups; };
    static constexpr Limit251 limits251[] = { @LIMITS@ };
    static_assert(limits251[1].links == limit251 && limit251 < wideFirst251);
    static_assert(limits251[1].implementations == std::size(recipes251));
    static constexpr std::string_view specialHeader251(Index group) {
        switch (group) {
            @HEADERS@
            default: return {};
        }
    }
    static Implementation::Origin specialOrigin251(Index group, OUString const& file) {
        switch (group) {
            @ORIGINS@
            default: return {};
        }
    }
    struct Cursor251 {
        std::string_view rest;
        bool take(std::string_view value) {
            if (!rest.starts_with(value)) return false;
            rest.remove_prefix(value.size());
            return true;
        }
        bool name(Index key, std::string_view* spelling = nullptr) {
            const auto base = prefixes[bytes[key]];
            const auto n = base ? bytes[base-1] : 0;
            const auto m = bytes[key+1];
            if (spelling) *spelling = rest.substr(0,n+m);
            auto data = reinterpret_cast<char const*>(bytes);
            return take({data+base,static_cast<Index>(n)}) && take({data+key+2,m});
        }
        bool constructor(Index key, std::string_view id) {
            if (!key) return true;
            if (!take(" constructor=\"")) return false;
            bool suffix = key == 8191;
            if (key < 8190) {
                const auto p = factoryBytes+key-1;
                if (!take({reinterpret_cast<char const*>(p+2),p[0]})) return false;
                id.remove_prefix(id.size()-(p[1]&127));
                suffix = p[1]&128;
            }
            if (rest.size()<id.size()) return false;
            for (Index i=0; i<id.size(); ++i)
                if (rest[i]!=normalized251(id[i])) return false;
            rest.remove_prefix(id.size());
            return (!suffix || take(suffix251)) && take("\"");
        }
    };
    // Check every byte, including structure, special loaders, singleton
    // spellings and the last newline. No live state changes on a mismatch.
    static bool matches251(std::string_view input, Limit251 start, Limit251 stop) {
        Cursor251 c{input};
        if (input.size()!=stop.length) return false;
        if (!c.take("<?xml version=\"1.0\"?>\n<components xmlns=\"http://openoffice.org/2010/uno-components\">"))
            return false;
        Index slot = start.links, group = start.groups;
        for (Index row=start.implementations; row<stop.implementations; ++row) {
            if (row==start.implementations || (recipes251[row-1]&0x8000)) {
                auto header = specialHeader251(group);
                if (!header.empty()) {
                    if (!c.take(header)) return false;
                } else if (!c.take("<component loader=\"com.sun.star.loader.SharedLibrary\" environment=\"gcc3\" uri=\"")
                           || !c.take(directory251(group)) || !c.take(library251(group)) || !c.take("\">"))
                    return false;
                ++group;
            }
            const auto flags = recipes251[row];
            constexpr std::string_view single = " single-instance=\"true\"";
            std::string_view id;
            if (!c.take("<implementation name=\"") || !c.name(installed251[slot++].key,&id)
                || !c.take("\"") || ((flags&0x4000) && !c.take(single))
                || !c.constructor(flags&8191,id)
                || ((flags&0x6000)==0x2000 && !c.take(single))) return false;
            if (slot<stop.links && (installed251[slot].owner&3)) {
                if (!c.take(">")) return false;
                do {
                    const auto& alias = installed251[slot++];
                    if (!c.take((alias.owner&3)==Service ? "<service name=\"" : "<singleton name=\"")
                        || !c.name(alias.key) || !c.take("\"/>")) return false;
                } while (slot<stop.links && (installed251[slot].owner&3));
                if (!c.take("</implementation>")) return false;
            } else if (!c.take("/>")) return false;
            if ((flags&0x8000) && !c.take("</component>")) return false;
        }
        return group==stop.groups && slot==stop.links && c.rest=="</components>\n";
    }
    void publishFile251(OUString const& file, Limit251 stop) {
        while (rows.size()<stop.implementations) {
            auto origin = specialOrigin251(components.size(),file);
            unsigned flags;
            do {
                flags = recipes251[rows.size()];
                const unsigned key = flags&8191;
                Row row{};
                row.first = shared251;
                row.single = (flags&0x2000)!=0;
                row.form = key==8191 ? Implementation::Form::Suffixed :
                           key==8190 ? Implementation::Form::Stem : Implementation::Form::Explicit;
                row.detail = key<8190 ? key*2 : 0;
                rows.push_back(row);
                do {
                    const auto& cell = installed251[shared251];
                    const auto base = prefixes[bytes[cell.key]];
                    publish251(static_cast<Kind>(cell.owner&3),
                               (base ? bytes[base-1] : 0) + bytes[cell.key+1]);
                } while (shared251<stop.links && (installed251[shared251].owner&3));
            } while (!(flags&0x8000));
            components.push_back({origin,rows.size(),origin.is() ? OUString() : file});
        }
    }
    bool installedFile251(xmlreader::XmlReader const& reader) {
        const auto& file = reader.getUrl();
        if (removed || !slots.empty() || !file.endsWith(u"/services.rdb")) return false;
        const bool office = shared251!=0;
        const auto start = office ? limits251[0] : Limit251{};
        const auto stop = limits251[office];
        if (shared251!=start.links || rows.size()!=start.implementations ||
            components.size()!=start.groups) return false;
        if (!matches251(reader.initialXml251(),start,stop)) return false;
        publishFile251(file,stop);
        return true;
    }
