void set_selection_mode(SelectionMode mode) override {
    if(mode==SelectionMode::Single) {
        if(part.selection && part.ops.handle && !part.operate(SELMODE251))
            fail251(model->file,part.id,__func__);
        part.selection.reset();
        return;
    }
    int policy=mode==SelectionMode::NONE?NOSEL251:
        mode==SelectionMode::Multiple?MULTI251:RANGE251_SEL;
    if(part.selection && part.selection->wire.mode==policy) return;
    if(!part.selection) part.selection=std::make_unique<Selection251>();
    auto& s=*part.selection;
    s.wire.mode=policy;s.wire.dirty=1;
    if(s.multiple()) {
        s.flags.resize(keys.size());
        if(part.choice>=0) s.flags[part.choice]=1;
    } else {s.flags.clear();part.choice=-1;}
    s.sync(part.tree.get());
    if(part.ops.handle && !part.optionsChanged && !part.operate(SELMODE251,reinterpret_cast<int*>(&s.wire)))
        fail251(model->file,part.id,__func__);
}
bool is_selected(const TreeIter& it) const override {
    int i=pos251(it);
    return i>=0 && (part.selection?bool(part.selection->multiple() && part.selection->flags[i]):i==part.choice);
}
std::vector<int> get_selected_rows() const override {
    std::vector<int> rows;
    if(!part.selection) {if(part.choice>=0) rows.push_back(part.choice);}
    else {
        auto& flags=part.selection->flags;
        for(size_t i=0;i<flags.size();++i) if(flags[i]) rows.push_back(i);
    }
    return rows;
}
int count_selected_rows() const override {
    if(!part.selection) return int(part.choice>=0);
    auto& flags=part.selection->flags;
    return std::count(flags.begin(),flags.end(),1);
}
void do_remove_selection() override {
    auto rows=get_selected_rows();
    RowIter it(*this);
    for(auto i=rows.rbegin();i!=rows.rend();++i)
        if(assign251(it,*i)) do_remove(it);
}
std::unique_ptr<TreeIter> get_dest_row_at_pos(const Point& point,bool drag,bool scroll) override {
    int args[4]={int(point.X()),int(point.Y()),drag,scroll};
    if(part.optionsChanged || !part.operate(ROWAT251,args)) return {};
    int i=args[0];
    if(part.tree) {
        if(size_t(i)>=part.tree->visible.size()) return {};
        i=part.tree->visible[i];
        if(drag && part.tree->nodes[i].disabled) {unset_drag_dest_row();return {};}
    }
    auto it=make_iterator(nullptr);
    if(!assign251(*it,i)) return {};
    return it;
}
void unset_drag_dest_row() override {part.operate(ROWAT251);}
