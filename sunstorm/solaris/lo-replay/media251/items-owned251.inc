struct RowIter final : public TreeIter {
    unsigned long token=0;
    mutable size_t hint=0;
    explicit RowIter(const ItemView& v):TreeIter(v){}
    bool equal(const TreeIter& other) const override {
        auto* o=dynamic_cast<const RowIter*>(&other);
        return o && &getItemView()==&o->getItemView() && token==o->token;
    }
};
std::vector<unsigned long> keys;
unsigned long sequence=0;
int& cursor=part.itemCursor;
int pos251(const TreeIter& it) const {
    auto* r=dynamic_cast<const RowIter*>(&it);
    if(!r || &it.getItemView()!=this) return -1;
    if(r->hint<keys.size() && keys[r->hint]==r->token) return int(r->hint);
    auto found=std::find(keys.begin(),keys.end(),r->token);
    if(found==keys.end()) return -1;
    r->hint=found-keys.begin();
    return int(r->hint);
}
bool assign251(TreeIter& it,int i) const {
    if(i<0 || size_t(i)>=keys.size()) return false;
    auto* r=dynamic_cast<RowIter*>(&it);
    if(!r || &it.getItemView()!=this) return false;
    r->hint=i;r->token=keys[i];return true;
}
void add251(int i,const OUString* text,const OUString* id,TreeIter* ret) {
    if(i<0 || size_t(i)>keys.size()) i=keys.size();
    part.options.emplace(part.options.begin()+i,text?*text:OUString(),id?*id:OUString());
    if(multi251()) part.selection->flags.insert(part.selection->flags.begin()+i,0);
    keys.insert(keys.begin()+i,++sequence);
    if(part.choice>=i) ++part.choice;
    if(cursor>=i) ++cursor;
    if(ret) assign251(*ret,i);
    part.invalidateOptions251();
}
std::unique_ptr<TreeIter> make_iterator(const TreeIter* orig) const override {
    auto r=std::make_unique<RowIter>(*this);
    if(orig) assign251(*r,pos251(*orig));
    return r;
}
std::unique_ptr<TreeIter> get_iterator(int i) const override {
    auto r=std::make_unique<RowIter>(*this);
    if(i<0 || i>=n_children() || !assign251(*r,part.tree?part.tree->child(-1,i):i)) return {};
    return r;
}
bool get_iter_first(TreeIter& it) const override {
    return assign251(it,0);
}
bool iter_next_sibling(TreeIter& it) const override {
    int i=pos251(it);
    if(i<0) return false;
    if(!part.tree) return assign251(it,i+1);
    int next=part.tree->end(i);
    return next<int(keys.size()) && part.tree->nodes[next].depth==part.tree->nodes[i].depth && assign251(it,next);
}
int get_iter_index_in_parent(const TreeIter& it) const override {
    int i=pos251(it);
    if(!part.tree || i<0) return i;
    int n=0;
    for(int j=part.tree->parent(i)+1;j<i;j=part.tree->end(j)) ++n;
    return n;
}
int n_children() const override {return part.tree?part.tree->count(-1):int(keys.size());}
OUString get_id(const TreeIter& it) const override {
    int i=pos251(it);return i<0?OUString():part.options[i].m_sId;
}
void set_id(const TreeIter& it,const OUString& id) override {
    int i=pos251(it);if(i>=0) part.options[i].m_sId=id;
}
OUString get_selected_text() const override {
    return size_t(part.choice)>=part.options.size()?OUString():part.options[part.choice].m_sItem;
}
std::unique_ptr<TreeIter> get_selected() const override {
    auto it=make_iterator(nullptr);
    if(!assign251(*it,part.choice)) return {};
    return it;
}
std::unique_ptr<TreeIter> get_cursor() const override {
    auto it=make_iterator(nullptr);
    if(!assign251(*it,cursor)) return {};
    return it;
}
void moveCursor251(int index) {
    cursor=index;
    if(!part.ops.handle || part.optionsChanged || index<0) return;
    int pos=part.tree?part.tree->screen(index):index;
    if(pos>=0 && !part.operate(LISTCURSOR251,&pos)) fail251(model->file,part.id,__func__);
}
void do_set_cursor(const TreeIter& it) override {moveCursor251(pos251(it));}
bool multi251() const {return part.selection && part.selection->multiple();}
void do_select(const TreeIter& it) override {
    int i=pos251(it);
    if(i<0 || (part.tree && part.tree->nodes[i].disabled)) return;
    if(!part.selection) part.choice=i;
    else if(multi251()) {
        auto& s=*part.selection;
        s.wire.dirty=1;
        if(s.wire.mode==RANGE251_SEL && part.choice>=0) {
            for(int row=std::min(i,part.choice);row<=std::max(i,part.choice);++row)
                if(!part.tree || !part.tree->nodes[row].disabled) s.flags[row]=1;
        } else s.flags[i]=1;
        if(part.choice<0 || i<part.choice) part.choice=i;
    }
}
void do_unselect(const TreeIter& it) override {
    int i=pos251(it);
    if(i<0) return;
    if(multi251()) {part.selection->wire.dirty=1;part.selection->flags[i]=0;}
    if(part.choice==i) part.choice=multi251()?part.selection->first():-1;
}
void do_select_all() override {
    if(part.selection) part.selection->wire.dirty=1;
    if(part.selection) {
        if(multi251()) {
            for(size_t i=0;i<keys.size();++i) part.selection->flags[i]=!part.tree || !part.tree->nodes[i].disabled;
            part.choice=part.selection->first();
        }
        return;
    }
    if(keys.size()>1) fail251(model->file,part.id,__func__);
    if(!keys.empty()) part.choice=0;
}
void do_unselect_all() override {
    if(part.selection) part.selection->wire.dirty=1;
    if(multi251()) std::fill(part.selection->flags.begin(),part.selection->flags.end(),0);
    part.choice=-1;
}
void do_remove(const TreeIter& it) override {
    int i=pos251(it);
    if(i<0) return;
    int end=part.tree?part.tree->end(i):i+1;
    if(part.tree) part.tree->nodes.erase(part.tree->nodes.begin()+i,part.tree->nodes.begin()+end);
    if(multi251()) {
        auto& flags=part.selection->flags;
        flags.erase(flags.begin()+i,flags.begin()+end);
    }
    keys.erase(keys.begin()+i,keys.begin()+end);
    part.options.erase(part.options.begin()+i,part.options.begin()+end);
    for(auto* v:{&part.choice,&cursor}) {
        if(*v>=end) *v-=end-i;else if(*v>=i) *v=-1;
    }
    if(multi251() && part.choice<0) part.choice=part.selection->first();
    part.invalidateOptions251();
}
void do_clear() override {
    if(part.tree) {part.tree->nodes.clear();part.tree->visible.clear();}
    if(multi251()) part.selection->flags.clear();
    keys.clear();part.options.clear();cursor=part.choice=-1;part.invalidateOptions251();
}
void selected_foreach(const std::function<bool(TreeIter&)>& fn) override {
    if(!multi251()) {if(auto it=get_selected()) fn(*it);return;}
    std::vector<unsigned long> selected;
    for(size_t i=0;i<keys.size();++i) if(part.selection->flags[i]) selected.push_back(keys[i]);
    RowIter it(*this);
    size_t hint=0;
    for(auto token:selected) {
        while(hint<keys.size() && keys[hint]!=token) ++hint;
        it.token=token;it.hint=hint;
        if(pos251(it)>=0 && fn(it)) break;
    }
}
void changed251(Part251& v) override {
    if(&v!=&part) return;
    if(!part.columns || part.columns->clicked<0) cursor=part.eventRow;
    dispatchRow251(v);
}

tools::Rectangle rowBox251(const TreeIter& it) const {
    int args[4]={part.tree?part.tree->screen(pos251(it)):pos251(it)};
    if(!part.operate(LISTBOX251,args)) return {};
    return tools::Rectangle(Point(args[0],args[1]),Size(args[2],args[3]));
}
void scroll251(int index) {
    if(index<0 || index>=int(keys.size())) return;
    if(part.tree) index=part.tree->screen(index);
    if(index<0) return;
    part.layout.value=index;
    if(part.ops.handle && !part.optionsChanged) part.operate(LISTSCROLL251,&index);
}
