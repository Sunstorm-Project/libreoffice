struct ComboState251 {
    combo251 wire{};
    OString current;
    // Only decorated rows own surfaces. The native menu borrows callbacks
    // from this model for its lifetime, including duplicate recent rows.
    std::map<int,std::unique_ptr<Surface251>> art;
    std::vector<canvas251*> icons;
    void shiftArt(int pos,int delta) {
        if(art.empty()) return;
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
