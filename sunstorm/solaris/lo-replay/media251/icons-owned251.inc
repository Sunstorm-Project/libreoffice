int get_item_width() const override {return part.layout.vertical;}
void set_item_width(int n) override {
    if(n>4096) fail251(model->file,part.id,"icon size");
    if(n<=0) n=(part.layout.count>>LIST_COLUMNS_SHIFT251)?24:64;
    if(n!=part.layout.vertical) {part.layout.vertical=n;part.invalidateOptions251();}
}
int count_selected_items() const override {
    if(!multi251()) return int(part.choice>=0);
    const auto& flags=part.selection->flags;
    return int(std::count(flags.begin(),flags.end(),1));
}
void set_text(int i,const OUString& text) override {
    if(i>=0 && i<n_children()){part.options[i].m_sItem=text;part.invalidateOptions251();}
}
void do_scroll_to_item(const TreeIter& it) override {scroll251(pos251(it));}
int insertIcon251(int i,const OUString* text,const OUString* id,TreeIter* ret) {
    if(i<0 || i>int(keys.size())) i=keys.size();
    if(part.tree) part.tree->nodes.emplace(part.tree->nodes.begin()+i);
    add251(i,text,id,ret);
    return i;
}
void do_insert(int i,const OUString* text,const OUString* id,const OUString* icon,TreeIter* ret) override {
    i=insertIcon251(i,text,id,ret);
    if(icon) rowImage251(i,0,*icon,{});
}
void do_insert(int i,const OUString* text,const OUString* id,const Bitmap* image,TreeIter* ret) override {
    i=insertIcon251(i,text,id,ret);
    if(image) rowImage251(i,0,{},*image);
}
void insert_separator(int pos,const OUString* id) override {
    int i=insertIcon251(pos,nullptr,id,nullptr);
    auto& node=itemTree251().nodes[i];
    node.disabled=node.separator=true;
}
void set_image(int i,VirtualDevice& dev) override {
    rowImage251(i,0,{},dev.GetBitmap(Point(),dev.GetOutputSize()));
}
void set_item_accessible_name(int i,const OUString& name) override {decoration251(i).accessible=name;}
void set_item_tooltip_text(int i,const OUString& text) override {decoration251(i).tip=text;}
OUString get_item_tooltip_text(const TreeIter& it) const override {
    int i=pos251(it);
    if(i<0 || !part.tree) return {};
    auto& d=part.tree->nodes[i].decor;
    return d?d->tip:OUString();
}
tools::Rectangle get_rect(const TreeIter& it) const override {return rowBox251(it);}

void dispatchRow251(Part251& v) {
    if(v.active) {
        RowIter it(*this);
        if(assign251(it,v.eventRow)) signal_item_activated(it);
    }
    else signal_selection_changed();
}
