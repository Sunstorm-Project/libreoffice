struct ComboState251 {
    combo251 wire{};
    OString current;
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
