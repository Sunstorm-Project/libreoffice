// SPDX-License-Identifier: MPL-2.0
    // One short-lived query per open form, independent of the number of
    // rows. Never copy a second list or search XmList's padded captions.
    struct ListSearch251 {
        Part251* row=nullptr;
        OUString prefix;
        sal_uInt32 time=0;
        int position=0;
    };
    std::unique_ptr<ListSearch251> listSearch;
    int findPrefix251(Part251& p,const listkey251& event) {
        if(p.kind!=LIST251 || p.layout.hidden || p.optionsChanged ||
           event.length<=0 || event.length>int(sizeof(event.bytes))) return 0;
        const auto key=OStringToOUString(OString(event.bytes,event.length),osl_getThreadTextEncoding());
        if(key.isEmpty()) return 0;
        const int count=p.tree?int(p.tree->visible.size()):int(p.options.size());
        if(!count) return -1;
        const sal_uInt32 now=event.time;
        if(!listSearch) listSearch=std::make_unique<ListSearch251>();
        auto& s=*listSearch;
        const bool extend=s.row==&p && now-s.time<1000 && event.position==s.position;
        const bool cycle=extend && s.prefix.equalsIgnoreAsciiCase(key);
        OUString query=key;
        if(extend && !cycle) query=s.prefix+key;
        if(query.getLength()>256) return -1;
        int pos=event.position>0 && event.position<=count?event.position-1:-1;
        if(pos<0) pos=0;
        else if(!extend || cycle) pos=(pos+1)%count;
        for(int left=count;left>0;--left,pos=(pos+1)%count) {
            int row=p.tree?p.tree->visible[pos]:pos;
            if(row<0 || row>=int(p.options.size())) return 0;
            const auto* node=p.tree?&p.tree->nodes[row]:nullptr;
            if(node && (node->disabled || node->separator)) continue;
            const OUString* text=&p.options[row].m_sItem;
            if(p.layout.ncols && !p.layout.columns[0].visible) text=nullptr;
            if((!text || text->isEmpty()) && node && node->cells) {
                for(int col=1;col<p.layout.ncols && col<int(node->cells->size());++col) {
                    const auto& candidate=(*node->cells)[col];
                    if(!p.layout.columns[col].visible || candidate.text.isEmpty()) continue;
                    text=&candidate.text;
                    break;
                }
            }
            if(!text || !text->startsWithIgnoreAsciiCase(query)) continue;
            s.row=&p;s.time=now;s.prefix=query;s.position=pos+1;
            return s.position;
        }
        // No match consumes the character without selecting another row.
        return -1;
    }
