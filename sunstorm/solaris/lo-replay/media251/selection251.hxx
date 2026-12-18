// Allocate only for a non-default policy. Flags follow model order even
// when the Motif list contains only the expanded subset of the rows.
struct Selection251 {
    selection251 wire{};
    std::vector<unsigned char> flags;
    bool multiple() const {return wire.mode==MULTI251 || wire.mode==RANGE251_SEL;}
    int first() const {
        auto i=std::find(flags.begin(),flags.end(),1);
        return i==flags.end()?-1:int(i-flags.begin());
    }
    void sync(const Hierarchy251* h) {
        wire.flags=flags.data();
        wire.visible=h?h->visible.data():nullptr;
    }
    void receive(const Hierarchy251* h) {
        wire.dirty=1;
        if(!multiple()) {wire.positions=nullptr;wire.count=0;return;}
        if(h) {for(int i:h->visible) flags[i]=0;}
        else std::fill(flags.begin(),flags.end(),0);
        int low=0,high=0;
        if(wire.mode==RANGE251_SEL && wire.count) {
            auto bounds=std::minmax_element(wire.positions,wire.positions+wire.count);
            low=*bounds.first;high=*bounds.second;
        }
        int n=low?high-low+1:wire.count;
        for(int j=0;j<n;++j) {
            int i=(low?low+j:wire.positions[j])-1;
            if(i<0 || size_t(i)>=(h?h->visible.size():flags.size())) continue;
            if(h) {
                i=h->visible[i];
                if(h->nodes[i].disabled) continue;
            }
            flags[i]=1;
        }
        wire.positions=nullptr;wire.count=0;
    }
};
