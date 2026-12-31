bool sorted251=false,ascending251=true,bulk251=false;
int sortColumn251=-1;
void swap(int a,int b) override {
    if(a==b || a<0 || b<0 || a>=n_children() || b>=n_children()) return;
    if(part.tree) {
        auto& h=*part.tree;
        int first=h.child(-1,std::min(a,b)),second=h.child(-1,std::max(a,b));
        int mid=h.end(first),end=h.end(second);
        auto selected=get_selected(),current=get_cursor();
        auto exchange=[&](auto& v) {
            auto begin=v.begin();
            std::rotate(begin+first,begin+second,begin+end);
            std::rotate(begin+first+(end-second),begin+mid+(end-second),begin+end);
        };
        if(multi251()) exchange(part.selection->flags);
        exchange(keys);exchange(part.options);exchange(h.nodes);
        if(selected) part.choice=pos251(*selected);
        if(current) cursor=pos251(*current);
        part.invalidateOptions251();
        return;
    }
    flatSwap251(a,b);
}
void flatSwap251(int a,int b) {
    if(part.tree) std::swap(part.tree->nodes[a],part.tree->nodes[b]);
    if(multi251()) std::swap(part.selection->flags[a],part.selection->flags[b]);
    std::swap(keys[a],keys[b]);
    std::swap(part.options[a],part.options[b]);
    for(auto* index:{&part.choice,&cursor}) {
        if(*index==a) *index=b;
        else if(*index==b) *index=a;
    }
    part.invalidateOptions251();
}
bool before251(int a,int b) const {
        int cmp;
        if(m_aCustomSort) {
            RowIter left(*this),right(*this);
            assign251(left,a);assign251(right,b);
            cmp=m_aCustomSort(left,right);
        } else cmp=cellText251(a,sortColumn251).compareTo(cellText251(b,sortColumn251));
        return ascending251?cmp<0:cmp>0;
}
void reposition251(int row) {
    if(!sorted251 || bulk251 || row<0) return;
    if(part.tree) {resort251();return;}
    // Search the already sorted portions on either side of this row.
    int lo=0,hi=n_children();
    if(row>0 && before251(row,row-1)) {
        hi=row;
        while(lo<hi) {
            int mid=lo+(hi-lo)/2;
            if(before251(row,mid)) hi=mid; else lo=mid+1;
        }
        while(row>lo) {swap(row,row-1);--row;}
    } else if(row+1<hi && before251(row+1,row)) {
        lo=row+1;
        while(lo<hi) {
            int mid=lo+(hi-lo)/2;
            if(before251(mid,row)) lo=mid+1; else hi=mid;
        }
        while(row+1<lo) {swap(row,row+1);++row;}
    }
}
void resort251() {
    if(!sorted251 || bulk251 || keys.size()<2) return;
    // Compare against the original model so a controller's comparison
    // callback sees stable iterators. Permute the rows in place afterwards.
    std::vector<int> order;
    order.reserve(keys.size());
    auto visit=[this,&order](auto&& self,int parent)->void {
        std::vector<int> siblings;
        for(int j=parent+1;j<int(keys.size());j=part.tree?part.tree->end(j):j+1) {
            if(parent>=0 && part.tree->nodes[j].depth<=part.tree->nodes[parent].depth) break;
            siblings.push_back(j);
        }
        std::stable_sort(siblings.begin(),siblings.end(),[this](int a,int b){return before251(a,b);});
        for(int i:siblings) {
            order.push_back(i);
            if(part.tree && i+1<int(keys.size()) && part.tree->nodes[i+1].depth>part.tree->nodes[i].depth)
                self(self,i);
        }
    };
    visit(visit,-1);
    for(int start=0;start<int(order.size());++start) {
        int i=start;
        while(order[i]!=start) {
            int next=order[i];
            flatSwap251(i,next);
            order[i]=i;
            i=next;
        }
        order[i]=i;
    }
}
void make_sorted() override {
    sorted251=ascending251=true;
    if(sortColumn251<0) sortColumn251=0;
    resort251();
}
void make_unsorted() override {sorted251=false;}
bool get_sort_order() const override {return ascending251;}
void set_sort_order(bool ascending) override {ascending251=ascending;resort251();}
int get_sort_column() const override {return sortColumn251;}
void set_sort_column(int col) override {
    sortColumn251=col;
    if(col<0) make_unsorted();else resort251();
}
void set_sort_func(const std::function<int(const TreeIter&,const TreeIter&)>& cmp) override {
    m_aCustomSort=cmp;
    resort251();
}
void bulk_insert_for_each(int count,const std::function<void(TreeIter&,int)>& fill,
                          const TreeIter* parent,const std::vector<int>* widths,bool,bool) override {
    if(count<0 || bulk251) fail251(model->file,part.id,__func__);
    if(widths && !widths->empty()) set_column_fixed_widths(*widths);
    int start=0;
    Hierarchy251::Node row;
    if(parent) {
        auto& h=hierarchy251();
        int root=checkRow251(*parent);
        if(h.nodes[root].depth>=1023) fail251(model->file,part.id,"tree depth");
        row.depth=h.nodes[root].depth+1;
        start=root+1;
        int stop=h.end(root);
        auto adjust=[=](int index) {
            return index<start?index:index<stop?-1:index-stop+start+count;
        };
        part.choice=adjust(part.choice);
        cursor=adjust(cursor);
        h.nodes.erase(h.nodes.begin()+start,h.nodes.begin()+stop);
        if(multi251()) {
            auto& flags=part.selection->flags;
            flags.erase(flags.begin()+start,flags.begin()+stop);
        }
        keys.erase(keys.begin()+start,keys.begin()+stop);
        part.options.erase(part.options.begin()+start,part.options.begin()+stop);
    } else do_clear();
    // Allocate siblings together so a trailing subtree moves only once.
    size_t old=keys.size();
    part.options.reserve(old+count);
    for(int i=0;i<count;++i) part.options.emplace_back(OUString(),OUString());
    if(start<int(old)) std::rotate(part.options.begin()+start,part.options.begin()+old,part.options.end());
    if(part.tree) part.tree->nodes.insert(part.tree->nodes.begin()+start,count,row);
    if(multi251()) {
        auto& flags=part.selection->flags;
        flags.insert(flags.begin()+start,count,0);
        part.choice=part.selection->first();
    }
    keys.insert(keys.begin()+start,count,0);
    unsigned long first=sequence+1;
    for(int i=0;i<count;++i) keys[start+i]=++sequence;
    part.invalidateOptions251();
    bulk251=true;
    try {
        RowIter iter(*this);
        for(int i=0;i<count;++i) {
            iter.token=first+i;
            iter.hint=start+i;
            checkRow251(iter);
            fill(iter,i);
        }
    } catch(...) {bulk251=false;throw;}
    bulk251=false;
    resort251();
}

void queue_draw() override {part.operate(LISTREDRAW251);}
tools::Rectangle get_row_area(const TreeIter& it) const override {return rowBox251(it);}
int vadjustment_get_value() const override {
    int args[2]={};
    if(part.operate(LISTREAD251,args)) return part.tree && args[0]>=0 && args[0]<int(part.tree->visible.size())?part.tree->visible[args[0]]:args[0];
    return n_children()?std::clamp(part.layout.value,0,n_children()-1):-1;
}
void vadjustment_set_value(int v) override {scroll251(v);}
