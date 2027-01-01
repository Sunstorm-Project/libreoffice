struct ComboState251 {
    combo251 wire{};
    OString current;
    // Only decorated rows own surfaces. The native menu borrows callbacks
    // from this model for its lifetime, including duplicate recent rows.
    // Named images are immutable during synchronous button painting.
    // Keep one shared surface for adjacent repeated icons, never for bitmaps.
    std::map<int,std::shared_ptr<Surface251>> art;
    std::shared_ptr<Surface251> namedArt(int pos,const OUString& name) {
        auto near=art.lower_bound(pos);
        if(near!=art.end() && near->second->name==name) return near->second;
        if(near!=art.begin() && std::prev(near)->second->name==name)
            return std::prev(near)->second;
        auto surface=std::make_shared<Surface251>();
        surface->name=name;
        return surface;
    }
    // Only a displayed option containing escaped characters needs offsets.
    std::vector<int> positions;
    int toDisplay(int i) const {
        return i>=0 && size_t(i)<positions.size()?positions[i]:i;
    }
    int toModel(int i) const {
        if(positions.empty() || i<0) return i;
        return int(std::upper_bound(positions.begin(),positions.end(),i)-positions.begin())-1;
    }
    std::vector<canvas251*> icons;
    void shiftArt(int pos,int delta) {
        if(art.empty() || art.rbegin()->first<pos) return;
        decltype(art) shifted;
        for(auto& [i,s]:art) {
            if(delta<0 && i==pos) continue;
            shifted[i<pos?i:i+delta]=std::move(s);
        }
        art.swap(shifted);
    }
    std::vector<int> indices,cuts;
    std::vector<OUString> recent;
    int limit=0;
    bool sorted=false,completion=false,matchCase=false;
    void remember(const OUString& value) {
        if(limit<=0 || value.isEmpty()) return;
        recent.erase(std::remove(recent.begin(),recent.end(),value),recent.end());
        recent.insert(recent.begin(),value);
        if(int(recent.size())>limit) recent.resize(limit);
    }
};
