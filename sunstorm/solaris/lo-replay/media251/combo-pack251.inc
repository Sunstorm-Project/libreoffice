    // XmTextField in the C locale cannot represent every language name.
    // Show unrepresentable scalars explicitly. Keep the original Weld text
    // and ID for selection. Never transform arbitrary typed strings or paths.
    static bool optionLabel251(const OUString& text,OString& bytes,std::vector<int>* positions) {
        std::u16string display;
        if(positions) positions->push_back(0);
        for(sal_Int32 i=0;i<text.getLength();) {
            auto first=i;
            auto code=text.iterateCodePoints(&i);
            if(!code || (code>=0xd800 && code<=0xdfff) || code>0x10ffff) return false;
            OString unit;
            if(code<128 || encode(text.copy(first,i-first),unit))
                display.append(text.getStr()+first,i-first);
            else {
                display.append(u"[U+");
                for(int shift=code>0xfffff?20:code>0xffff?16:12;shift>=0;shift-=4)
                    display.push_back(u"0123456789ABCDEF"[(code>>shift)&15]);
                display.push_back(u']');
            }
            if(positions) positions->insert(positions->end(),i-first,int(display.size()));
        }
        return encode(OUString(std::u16string_view(display)),bytes);
    }
    static bool comboEntry251(Part251& p,const OUString& text,int choice) {
        auto& c=*p.combo;
        c.positions.clear();
        if(encode(text,c.current)) return true;
        if(choice<0 || size_t(choice)>=p.options.size() ||
           text!=p.options[choice].m_sItem || p.mask || p.edit->limit>0) return false;
        // Only language entries with a spelling indicator are descriptive
        // names in editable fields. A listed pathname is still a pathname.
        auto mark=c.art.find(choice);
        if(mark==c.art.end() || (mark->second->name!=u"svx/res/notcheck.png" &&
                                 mark->second->name!=u"svx/res/lngcheck.png")) return false;
        return optionLabel251(text,c.current,&c.positions);
    }
    static bool packCombo251(Part251& p,item251& item) {
        auto& c=*p.combo;
        OStringBuffer rows;
        c.indices.clear();
        c.icons.clear();
        if(!c.art.empty() && !c.wire.render) {
            c.icons.resize(p.options.size(),nullptr);
            for(auto& [index,s]:c.art) {
                if(index<0 || size_t(index)>=c.icons.size()) return false;
                if(!s->callbacks.width && !s->prepare(layout251{})) {
                    std::fprintf(stderr,"weld251 combo image failed at row %d\n",index);
                    return false;
                }
                c.icons[index]=&s->callbacks;
            }
        }
        c.wire.icons=c.icons.empty()?nullptr:c.icons.data();
        auto append=[&](int i) {
            OString bytes;
            if(!controlText251(p,p.options[i].m_sItem,bytes) &&
               !optionLabel251(p.options[i].m_sItem,bytes,nullptr)) {
                std::fprintf(stderr,"weld251 invalid combo label at row %d\n",i);
                return false;
            }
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
            if(!comboEntry251(p,p.text,p.choice)) {
                std::fprintf(stderr,"weld251 unrepresentable combo entry at row %d\n",p.choice);
                return false;
            }
            c.wire.entry=c.current.getStr();
        }
        item={COMBO251,p.enabled,p.choice,int(c.indices.size()),reinterpret_cast<const char*>(&c.wire),COMBO_ROWS251};
        p.optionsChanged=false;
        return true;
    }
