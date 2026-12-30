// Preorder storage. Flat lists pay no per-row hierarchy cost.
struct Hierarchy251 {
    struct Cell {
        OUString text;
        signed char align=-1;
        unsigned char state=TRISTATE_INDET;
        bool toggle=false;
    };
    struct Decoration {
        struct Art {int column;OUString name;Bitmap image;};
        std::vector<Art> images;
        OUString tip,accessible;
        int rgb=-1;
        bool bold=false;
        std::map<int,bool> overrides;
        bool emphasis(int col) const {
            auto it=overrides.find(col);
            return it==overrides.end()?bold:it->second;
        }
        bool hasImage(int col) const {
            return std::any_of(images.begin(),images.end(),[col](auto& item){return item.column==col;});
        }
    };
    bool decorated=false;
    std::unique_ptr<Surface251> scratch;
    OString tooltip;
    struct Node {
        std::shared_ptr<Decoration> decor;
        std::shared_ptr<std::vector<Cell>> cells;
        unsigned short depth=0;
        unsigned char indent=0;
        TriState state=TRISTATE_FALSE;
        bool toggle=false;
        bool open=false,lazy=false,disabled=false,separator=false;
    };
    std::vector<Node> nodes;
    std::vector<int> visible;
    std::vector<treehit251> hits;
    bool expanders=true,toggle=false,radio=false;
    int clicks=0,action=0,focusToggle=-1;
    int size() const {return int(nodes.size());}
    int end(int i) const {
        if(i<0) return size();
        int j=i+1;
        while(j<size() && nodes[j].depth>nodes[i].depth) ++j;
        return j;
    }
    int parent(int i) const {
        if(i<0 || !nodes[i].depth) return -1;
        int depth=nodes[i].depth;
        while(i>0 && nodes[i-1].depth>=depth) --i;
        return i-1;
    }
    int child(int p,int n) const {
        int j=p+1;
        if(n<0) return end(p);
        int d=p<0?0:nodes[p].depth+1;
        while(n-- && j<size() && nodes[j].depth==d) j=end(j);
        return j;
    }
    int count(int p) const {
        int d=p<0?0:nodes[p].depth+1,n=0;
        for(int j=p+1;j<size() && nodes[j].depth==d;j=end(j)) ++n;
        return n;
    }
    bool branch(int i) const {
        return nodes[i].lazy || (i+1<size() && nodes[i+1].depth>nodes[i].depth);
    }
    void rebuild() {
        visible.clear();
        for(int i=0;i<size();) {
            visible.push_back(i);
            i=nodes[i].open?i+1:end(i);
        }
    }
    int screen(int i) const {
        auto it=std::lower_bound(visible.begin(),visible.end(),i);
        return it!=visible.end() && *it==i?int(it-visible.begin()):-1;
    }
};
