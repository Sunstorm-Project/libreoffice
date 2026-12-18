    static bool packCombo251(Part251& p,item251& item) {
        auto& c=*p.combo;
        OStringBuffer rows;
        c.indices.clear();
        auto append=[&](int i) {
            OString bytes;
            if(!encode(p.options[i].m_sItem,bytes)) return false;
            rows.append(bytes);rows.append(char(0));c.indices.push_back(i);
            return true;
        };
        for(const auto& value:c.recent) {
            for(int i=0;i<int(p.options.size());++i) if(p.options[i].m_sItem==value) {
                if(!append(i)) return false;
                break;
            }
        }
        c.wire.recent=c.indices.size();
        for(int i=0;i<int(p.options.size());++i) {
            if(i>0 && std::find(c.cuts.begin(),c.cuts.end(),i)!=c.cuts.end()) {
                rows.append(char(0));c.indices.push_back(-1);
            }
            if(!append(i)) return false;
        }
        p.bytes=rows.makeStringAndClear();
        c.wire.rows=p.bytes.getStr();
        c.wire.indices=c.indices.data();
        if(p.edit) {
            if(!encode(p.text,c.current)) return false;
            c.wire.entry=c.current.getStr();
        }
        item={COMBO251,p.enabled,p.choice,int(c.indices.size()),reinterpret_cast<const char*>(&c.wire),1};
        p.optionsChanged=false;
        return true;
    }
