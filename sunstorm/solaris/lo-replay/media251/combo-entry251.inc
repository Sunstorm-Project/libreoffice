bool filtersEntry251() const override {return part.edit && m_aEntryInsertTextHdl.IsSet();}
bool filterEntry251(OUString& text) override {
    auto handler=m_aEntryInsertTextHdl;
    return !handler.IsSet() || handler.Call(text);
}
bool comboPopup251() override {
    if(!m_aPopupToggledHdl.IsSet()) return false;
    signal_popup_toggled();
    return true;
}
bool entryActivate251() override {
    auto handler=m_aEntryActivateHdl;
    return handler.IsSet() && handler.Call(*this);
}
ComboState251& combo251state() const {return *part.combo;}
edit251& entry251() const {
    if(!part.edit) fail251(model->file,part.id,"combo without entry");
    return *part.edit;
}
void applyEntry251(int op) const {
    if(part.ops.handle && !part.operate(op)) fail251(model->file,part.id,__func__);
}
void set_entry_text(const OUString& text) override {
    auto& e=entry251();
    auto& c=combo251state();
    auto value=e.limit>0 && text.getLength()>e.limit?text.copy(0,e.limit):text;
    int index=find_text(value);
    if(!FormModel251::comboEntry251(part,value,index)) fail251(model->file,part.id,__func__);
    part.text=value;part.choice=index;part.dirtyText=false;
    c.wire.entry=c.current.getStr();
    e.value=c.wire.entry;
    applyEntry251(WRITETEXT251);
    e.value=nullptr;
    select_entry_region(-1,-1);
}
void select_entry_region(int start,int end) override {
    auto& e=entry251();
    int n=part.text.getLength();
    e.anchor=combo251state().toDisplay(start<0?n:std::min(n,start));
    e.cursor=combo251state().toDisplay(end<0?n:std::min(n,end));
    e.positioned=1;
    applyEntry251(SELECTTEXT251);
}
bool get_entry_selection_bounds(int& a,int& b) override {
    auto& e=entry251();
    applyEntry251(READTEXT251);
    a=combo251state().toModel(std::min(e.anchor,e.cursor));
    b=combo251state().toModel(std::max(e.anchor,e.cursor));
    return a!=b;
}
void set_entry_editable(bool enabled) override {
    entry251().editable=enabled;applyEntry251(EDITCONFIG251);
}
void set_entry_max_length(int count) override {
    entry251().limit=std::max(0,count);applyEntry251(EDITCONFIG251);
}
void set_entry_width_chars(int count) override {
    entry251().columns=count>0?std::min(count,32767):20;applyEntry251(EDITCONFIG251);
}
void set_entry_completion(bool enabled,bool sensitive) override {
    auto& c=combo251state();c.completion=enabled;c.matchCase=sensitive;
}
void clipboard251(int op) {
    if(!part.edit || !part.operate(op)) fail251(model->file,part.id,__func__);
}
void copy_entry_clipboard() override {clipboard251(COPY251);}
void cut_entry_clipboard() override {clipboard251(CUT251);}
void paste_entry_clipboard() override {clipboard251(PASTE251);}
vcl::Font get_entry_font() override {return get_font();}
bool get_popup_shown() const override {return part.operate(POPUPSHOWN251);}
int get_menu_button_width() const override {
    int width=0;
    if(part.operate(COMBO_WIDTH251,&width)) return width;
    return get_text_height()+8;
}
void set_max_drop_down_rows(int n) override {
    combo251state().wire.maxRows=std::max(0,n);
    part.invalidateOptions251();
}
int get_max_mru_count() const override {return combo251state().limit;}
void set_max_mru_count(int n) override {
    auto& c=combo251state();c.limit=std::max(0,n);
    if(int(c.recent.size())>c.limit) c.recent.resize(c.limit);
    part.invalidateOptions251();
}
std::vector<OUString> get_mru_entries() const override {return combo251state().recent;}
void set_mru_entries(const std::vector<OUString>& items) override {
    auto& c=combo251state();c.recent.clear();
    for(auto it=items.rbegin();it!=items.rend();++it)
        if(find_text(*it)>=0) c.remember(*it);
    part.invalidateOptions251();
}
void make_sorted() override {
    auto& c=combo251state();
    c.sorted=true;
    int selected=part.choice;
    if(valid(selected)) {
        auto text=get_text(selected);
        part.choice=0;
        for(int i=0;i<get_count();++i)
            if(get_text(i)<text || (i<selected && get_text(i)==text)) ++part.choice;
    }
    std::vector<int> order;
    for(int i=0;i<get_count();++i) order.push_back(i);
    std::stable_sort(order.begin(),order.end(),[&](int a,int b){return get_text(a)<get_text(b);});
    auto old=std::move(part.options);
    part.options.clear();part.options.reserve(order.size());
    auto art=std::move(c.art);c.art.clear();
    for(int i:order) {
        auto it=art.find(i);
        if(it!=art.end()) c.art[int(part.options.size())]=std::move(it->second);
        part.options.push_back(std::move(old[i]));
    }
    part.invalidateOptions251();
}
