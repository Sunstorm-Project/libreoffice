// SPDX-License-Identifier: MPL-2.0
    // Unlike a notebook page, a grid or box may contain several independent
    // builders. Keep each builder's IDs private. The mount list pins only
    // the models still borrowed by live Xt widgets.
    using Fragments251=std::multimap<Part251*,std::weak_ptr<FormModel251>>;
    std::unique_ptr<Fragments251> fragments;
    bool fragment=false;
    void attachFragment251(Part251& host,const std::shared_ptr<FormModel251>& child) {
        if(!fragments) fragments=std::make_unique<Fragments251>();
        fragments->emplace(&host,child);
    }
    bool fragmentChild251(const FormModel251* outer,const Part251& host,const Part251& row) const {
        return fragment && !row.logicalParent && pageHost==&host && pageOwner.lock().get()==outer;
    }
    void releaseBuilder251() {
        if(!fragment) {releasePanel251();return;}
        auto outer=pageOwner.lock();
        if(!outer || !pageHost || !outer->fragments) return;
        auto range=outer->fragments->equal_range(pageHost);
        for(auto it=range.first;it!=range.second;++it) {
            if(it->second.lock().get()!=this) continue;
            outer->fragments->erase(it);
            if(outer->fragments->empty()) outer->fragments.reset();
            pageHost=nullptr;
            pageOwner.reset();
            outer->layoutChanged251();
            return;
        }
    }
