Hierarchy251& hierarchy251() {return itemTree251();}
int checkRow251(const TreeIter& it) const {
    int i=pos251(it);
    if(i<0) fail251(model->file,part.id,"invalid tree iterator");
    return i;
}
void do_insert(const TreeIter* parent,int i,const OUString* text,const OUString* id,const OUString* icon,
               VirtualDevice* image,bool lazy,TreeIter* ret) override {
    if(icon || image) hierarchy251();
    if(parent || lazy || part.tree) {
        auto& h=hierarchy251();
        int p=parent?checkRow251(*parent):-1;
        i=h.child(p,i);
        Hierarchy251::Node node;
        if(p>=0) {
            if(h.nodes[p].depth>=1023) fail251(model->file,part.id,"tree depth");
            node.depth=h.nodes[p].depth+1;
        }
        node.lazy=lazy;
        h.nodes.insert(h.nodes.begin()+i,node);
    } else if(i<0 || i>n_children()) i=n_children();
    add251(i,text,id,ret);
    if(image) rowImage251(i,0,{},image->GetBitmap(Point(),image->GetOutputSize()));
    else if(icon) rowImage251(i,0,*icon,{});
    reposition251(i);
}
void do_insert_separator(int index,const OUString& id) override {
    hierarchy251();
    RowIter it(*this);
    bool old=bulk251;bulk251=true;
    do_insert(nullptr,index,nullptr,&id,nullptr,nullptr,false,&it);
    bulk251=old;
    auto& row=part.tree->nodes[checkRow251(it)];
    row.separator=row.disabled=true;
}
int do_iter_n_children(const TreeIter& it) const override {
    return part.tree?part.tree->count(checkRow251(it)):0;
}
bool do_iter_children(TreeIter& it) const override {
    int i=checkRow251(it);
    return part.tree && part.tree->end(i)>i+1 && assign251(it,i+1);
}
void do_set_children_on_demand(const TreeIter& it,bool lazy) override {
    auto& h=hierarchy251();auto& row=h.nodes[checkRow251(it)];
    row.lazy=lazy;if(lazy) row.open=false;part.invalidateOptions251();
}
bool get_children_on_demand(const TreeIter& it) const override {
    return part.tree && part.tree->nodes[checkRow251(it)].lazy;
}
bool iter_previous_sibling(TreeIter& it) const override {
    int i=pos251(it);
    if(i<=0) return false;
    if(!part.tree) return assign251(it,i-1);
    int j=i-1;
    while(j>=0 && part.tree->nodes[j].depth>part.tree->nodes[i].depth) --j;
    return j>=0 && part.tree->nodes[j].depth==part.tree->nodes[i].depth && assign251(it,j);
}
bool iter_parent(TreeIter& it) const override {
    return part.tree && assign251(it,part.tree->parent(checkRow251(it)));
}
int get_iter_depth(const TreeIter& it) const override {
    return part.tree?part.tree->nodes[checkRow251(it)].depth:0;
}
void set_extra_row_indent(const TreeIter& it,int levels) override {
    hierarchy251().nodes[checkRow251(it)].indent=std::clamp(levels,0,255);
    part.invalidateOptions251();
}
void set_show_expanders(bool show) override {hierarchy251().expanders=show;part.invalidateOptions251();}
bool get_row_expanded(const TreeIter& it) const override {
    return part.tree && part.tree->nodes[checkRow251(it)].open;
}
void expand_row(const TreeIter& it) override {
    int i=checkRow251(it);
    if(!part.tree || !part.tree->branch(i) || part.tree->nodes[i].open) return;
    bool lazy=part.tree->nodes[i].lazy;
    part.tree->nodes[i].lazy=false;
    auto token=life251();
    bool allow=signal_expanding(it);
    if(token.expired()) return;
    i=pos251(it);
    if(i<0 || !part.tree) return;
    if(!allow) part.tree->nodes[i].lazy=lazy;
    else part.tree->nodes[i].open=part.tree->branch(i);
    part.invalidateOptions251();
}
void collapse_row(const TreeIter& it) override {
    auto token=life251();
    if(!get_row_expanded(it) || !signal_collapsing(it) || token.expired()) return;
    int i=pos251(it);
    if(i<0 || !part.tree) return;
    part.tree->nodes[i].open=false;
    for(auto* index:{&part.choice,&cursor})
        if((index!=&part.choice || !multi251()) && *index>i && *index<part.tree->end(i)) *index=i;
    part.invalidateOptions251();
}
void do_scroll_to_row(const TreeIter& it) override {
    if(part.tree) {
        auto ancestor=make_iterator(&it);
        std::vector<std::unique_ptr<TreeIter>> chain;
        while(iter_parent(*ancestor)) chain.push_back(make_iterator(ancestor.get()));
        for(auto i=chain.rbegin();i!=chain.rend();++i) if(pos251(**i)>=0) expand_row(**i);
        if(part.tree) part.tree->rebuild();
    }
    scroll251(pos251(it));
}
void move_subtree(TreeIter& it,const TreeIter* newParent,int position) override {
    auto& h=hierarchy251();
    int start=checkRow251(it),end=h.end(start),p=newParent?checkRow251(*newParent):-1;
    if(p>=start && p<end) fail251(model->file,part.id,"cyclic tree move");
    int to=h.child(p,position);
    if(p==h.parent(start) && to>start && to<h.end(p)) to=h.end(to);
    int diff=(p<0?0:h.nodes[p].depth+1)-h.nodes[start].depth;
    for(int i=start;i<end;++i) if(h.nodes[i].depth+diff>1023) fail251(model->file,part.id,"tree depth");
    for(int i=start;i<end;++i) h.nodes[i].depth+=diff;
    auto rotate=[&](auto& rows) {
        if(to<start) std::rotate(rows.begin()+to,rows.begin()+start,rows.begin()+end);
        if(to>end) std::rotate(rows.begin()+start,rows.begin()+end,rows.begin()+to);
    };
    auto selected=get_selected(),current=get_cursor();
    if(multi251()) rotate(part.selection->flags);
    rotate(h.nodes);rotate(keys);rotate(part.options);
    if(selected) part.choice=pos251(*selected);
    if(current) cursor=pos251(*current);
    part.invalidateOptions251();resort251();
}
void enable_toggle_buttons(ColumnToggleType type) override {
    auto& h=hierarchy251();
    h.radio=type==ColumnToggleType::Radio;h.toggle=true;
    part.invalidateOptions251();
}
void set_clicks_to_toggle(int clicks) override {
    if(clicks<0 || clicks>2) fail251(model->file,part.id,__func__);
    hierarchy251().clicks=clicks;
}
void set_toggle(const TreeIter& it,TriState state,int col) override {
    auto& h=hierarchy251();
    auto& node=h.nodes[checkRow251(it)];
    if(col<-1 || col>32766) fail251(model->file,part.id,__func__);
    if(col<0) {
        node.toggle=true;
        node.state=state;
    } else {
        auto& cell=cell251(checkRow251(it),col);
        cell.toggle=true;
        cell.state=state;
    }
    part.invalidateOptions251();
}
TriState get_toggle(const TreeIter& it,int col) const override {
    if(!part.tree) return TRISTATE_INDET;
    auto& node=part.tree->nodes[checkRow251(it)];
    if(col==-1) {
        if(node.toggle) return node.state;
        if(part.tree->toggle) return TRISTATE_FALSE;
    }
    if(node.cells && col>=0 && col<int(node.cells->size()) && (*node.cells)[col].toggle)
        return static_cast<TriState>((*node.cells)[col].state);
    return TRISTATE_INDET;
}
void treeEvent251(const TreeIter& it,int action) {
    auto& h=*part.tree;
    int index=checkRow251(it);
    auto& node=h.nodes[index];
    if(action==3 || ((action==5 && h.clicks==2) || (action==0 && h.clicks==1))) {
        int col=action==3?h.focusToggle:-1;
        auto usable=[&](int c) {
            return c>=0 && node.cells && c<int(node.cells->size()) &&
                (*node.cells)[c].toggle && part.columns && c<int(part.columns->specs.size())
                && part.columns->specs[c].visible;
        };
        if(!usable(col)) {
            col=-1;
            if(!h.toggle && !node.toggle && node.cells)
                for(int c=0;c<int(node.cells->size());++c)
                    if(usable(c)) {col=c;break;}
        }
        if(!node.separator && (col>=0 || h.toggle || node.toggle)) {
            TriState value=get_toggle(it,col);
            bool radio=col<0?h.radio:part.columns->specs[col].radio;
            if(radio && value==TRISTATE_TRUE) return;
            set_toggle(it,value==TRISTATE_TRUE?TRISTATE_FALSE:TRISTATE_TRUE,col);
            signal_toggled({it,col});
            return;
        }
    }
    if(action==0 || action==6) {signal_selection_changed();return;}
    if(action==5) {
        auto token=life251();
        if(signal_item_activated(it) || token.expired()) return;
        // The activation handler can delete, reorder or replace the row.
        index=pos251(it);
        if(index<0 || !part.tree || !part.tree->branch(index)) return;
    }
    if(action==1 || (action!=2 && part.tree->nodes[index].open)) collapse_row(it);
    else expand_row(it);
}

void dispatchRow251(Part251& v) {
    if(part.columns && part.columns->clicked>=0) {
        int col=part.columns->clicked;
        part.columns->clicked=-1;
        signal_column_clicked(col);
    } else if(part.tree && part.eventRow>=0) {
        RowIter it(*this);
        if(assign251(it,part.eventRow)) treeEvent251(it,part.tree->action);
    } else if(v.active) {if(auto it=get_selected()) signal_item_activated(*it);}
    else signal_selection_changed();
}
