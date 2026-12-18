    int nextOrder=1;
    std::vector<Part251*> children251(Part251& parent) {
        std::vector<Part251*> list;
        for(auto& row:parts) if(row.logicalParent==&parent) list.push_back(&row);
        std::stable_sort(list.begin(),list.end(),[](auto* a,auto* b){return a->order<b->order;});
        return list;
    }
    void collect251(std::vector<Part251*>& result,bool actions) {
        int ordinal=0;
        for(auto& row:parts) {
            row.ordinal=ordinal++;
            if(row.kind<0 || !row.visible || (row.kind==ACTION251)!=actions) continue;
            auto* p=&row;
            while(p && !p->detached && (p->kind<0 || p->visible)) p=p->logicalParent;
            if(!p) result.push_back(&row);
        }
        if(nextOrder==1) return;
        std::stable_sort(result.begin(),result.end(),[](const Part251* a,const Part251* b) {
            auto depth=[](const Part251* p){int n=0;while(p->logicalParent){++n;p=p->logicalParent;}return n;};
            auto* original=a;auto* other=b;
            int x=depth(a),y=depth(b);
            while(x>y){a=a->logicalParent;--x;}
            while(y>x){b=b->logicalParent;--y;}
            if(a==b) return original!=other && original==a;
            while(a->logicalParent!=b->logicalParent){a=a->logicalParent;b=b->logicalParent;}
            if(a->order!=b->order) return a->order<b->order;
            return a->ordinal<b->ordinal;
        });
    }
