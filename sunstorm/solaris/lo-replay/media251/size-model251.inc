    std::deque<SizeSet251> sizeSets;
    bool readSizes(MotifTree251& tree) {
        for(const auto& spec:tree.sizeGroups251()) {
            auto mode=VclSizeGroupMode::Horizontal;
            auto it=spec.m_aProperties.find(u"mode"_ustr);
            if(it!=spec.m_aProperties.end()) {
                if(it->second==u"both") mode=VclSizeGroupMode::Both;
                else if(it->second==u"vertical") mode=VclSizeGroupMode::Vertical;
                else if(it->second==u"none") continue;
                else if(it->second!=u"horizontal") return false;
            }
            auto& group=sizeSets.emplace_back();
            group.mode=mode;
            for(const auto& id:spec.m_aWidgets) {
                auto* p=find(id);
                if(!p) return false;
                group.members.push_back(p);
            }
        }
        return true;
    }
    void assignSizes(const std::deque<SizeSet251>& groups) {
        for(const auto& group:groups) for(int axis=0;axis<2;++axis) {
            if(group.mode==VclSizeGroupMode::NONE ||
               (axis==0 && group.mode==VclSizeGroupMode::Vertical) ||
               (axis==1 && group.mode==VclSizeGroupMode::Horizontal)) continue;
            int first=0;
            for(auto* p:group.members) {
                auto it=std::find(rows.begin(),rows.end(),p);
                if(it==rows.end()) continue;
                int index=1+int(it-rows.begin());
                int& id=p->layout.sizeGroup[axis];
                if(!first) first=id?id:index;
                if(id && id!=first) {
                    int old=id;
                    for(auto* row:rows)
                        if(row->layout.sizeGroup[axis]==old) row->layout.sizeGroup[axis]=first;
                }
                id=first;
            }
        }
    }
