void do_set_cursor(int i) override {moveCursor251(i>=0 && i<n_children()?(part.tree?part.tree->child(-1,i):i):-1);}

void copy_iterator(const TreeIter& from,TreeIter& to) const override {
    assign251(to,pos251(from));
}
int find_id(const OUString& id) const override {
    for(int i=0,ordinal=0;i<int(keys.size());i=part.tree?part.tree->end(i):i+1,++ordinal)
        if(part.options[i].m_sId==id) return ordinal;
    return -1;
}
int find_text(const OUString& text) const override {
    for(int i=0,ordinal=0;i<int(keys.size());i=part.tree?part.tree->end(i):i+1,++ordinal)
        if(part.options[i].m_sItem==text) return ordinal;
    return -1;
}
OUString get_text(const TreeIter& it,int col) const override {
    int i=pos251(it);return i<0?OUString():cellText251(i,col);
}
void set_text(const TreeIter& it,const OUString& text,int col) override {
    int i=checkRow251(it);
    if(col>0) cell251(i,col).text=text;else part.options[i].m_sItem=text;
    part.invalidateOptions251();
    if(m_aCustomSort || std::max(0,col)==sortColumn251) reposition251(i);
}
void all_foreach(const std::function<bool(TreeIter&)>& fn) override {
    auto it=make_iterator(nullptr);
    if(!get_iter_first(*it)) return;
    do {if(fn(*it)) break;} while(iter_next(*it));
}
void visible_foreach(const std::function<bool(TreeIter&)>& fn) override {
    int args[2]={};
    if(!part.operate(LISTREAD251,args) || args[0]<0) return;
    int end=std::min(part.tree?int(part.tree->visible.size()):n_children(),args[0]+args[1]);
    RowIter it(*this);
    for(int i=args[0];i<end && assign251(it,part.tree?part.tree->visible[i]:i);++i) if(fn(it)) break;
}
bool changed_by_hover() const override {return part.hoverChange;}

int get_height_rows(int n) const override {
    if(n<=0) return 0;
    using Height=int(*)(metric_scope251*,void*,const char*,int);
    static const auto height=reinterpret_cast<Height>(FormModel251::resolve251("sst251_list_height_v1"));
    const char* pattern=part.ops.style?part.ops.style->pattern:nullptr;
    int pixels=height?height(&model->measurements,part.ops.handle,pattern,n):0;
    if(!pixels) fail251(model->file,part.id,"Motif list height");
    return pixels;
}
void set_sensitive(const TreeIter& it,bool enabled,int col) override {
    hierarchy251().nodes[checkRow251(it)].disabled=!enabled;part.invalidateOptions251();
}
bool get_sensitive(const TreeIter& it,int col) const override {
    return pos251(it)>=0 && (!part.tree || !part.tree->nodes[pos251(it)].disabled);
}
