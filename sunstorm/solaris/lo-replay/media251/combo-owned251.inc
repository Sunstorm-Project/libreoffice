std::shared_ptr<bool> picking;
bool valid(int i) const {return i>=0 && size_t(i)<part.options.size();}
void do_insert(int pos,const OUString& text,const OUString* id,const OUString* icon,VirtualDevice* image) override {
    if(part.combo->sorted) {
        pos=std::upper_bound(part.options.begin(),part.options.end(),text,
            [](const OUString& value,const auto& row){return value<row.m_sItem;})-part.options.begin();
    } else if(!valid(pos)) pos=part.options.size();
    for(auto& cut:part.combo->cuts) if(cut>pos) ++cut;
    part.options.emplace(part.options.begin()+pos,text,id?*id:OUString());
    part.combo->shiftArt(pos,1);
    if((icon && !icon->isEmpty()) || image) {
        if(icon && !icon->isEmpty()) {
            auto shared=part.combo->namedArt(pos,*icon);
            part.combo->art[pos]=std::move(shared);
        } else {
            auto s=std::make_shared<Surface251>();
            s->bitmap=image->GetBitmap(Point(),image->GetOutputSize());
            part.combo->art[pos]=std::move(s);
        }
    }
    if(part.choice>=pos) ++part.choice;
    part.dirtyState=true;part.invalidateOptions251();
}
void insert_vector(const std::vector<weld::ComboBoxEntry>& items,bool keep) override {
    if(!keep) clear();
    part.options.reserve(part.options.size()+items.size());
    for(auto& item:items) append(item);
}
void do_set_active(int i) override {
    if(part.edit) set_entry_text(get_text(i));
    part.choice=valid(i)?i:-1;part.dirtyState=true;part.invalidateOptions251();
}
void do_set_active_id(const OUString& id) override {
    do_set_active(find_id(id));
}
int get_count() const override {return int(part.options.size());}
void clear() override {
    part.combo->art.clear();part.combo->cuts.clear();
    part.combo->recent.clear();if(part.edit) set_entry_text(OUString());
    part.options.clear();part.choice=-1;part.dirtyState=true;part.invalidateOptions251();
}
int get_active() const override {return (valid(part.choice)?part.choice:-1);}
void remove(int i) override {
    if(valid(i)) {
        for(auto& cut:part.combo->cuts) if(cut>i) --cut;
        part.combo->shiftArt(i,-1);
        part.options.erase(part.options.begin()+i);
        if(part.choice==i) part.choice=-1;
        else if(part.choice>i) --part.choice;
        part.dirtyState=true;part.invalidateOptions251();
    }
}
OUString get_active_text() const override {return part.edit?part.text:get_text(part.choice);}
OUString get_text(int i) const override {
    return valid(i)?part.options[i].m_sItem:OUString();
}
OUString get_active_id() const override {return get_id(part.choice);}
OUString get_id(int i) const override {
    return valid(i)?part.options[i].m_sId:OUString();
}
void set_id(int i,const OUString& id) override {
    if(valid(i)){part.options[i].m_sId=id;part.dirtyState=true;part.invalidateOptions251();}
}
int find_text(const OUString& text) const override {
    for(int i=0;i<get_count();i++) if(get_text(i)==text) return i;
    return -1;
}
int find_id(const OUString& id) const override {
    for(int i=0;i<get_count();i++) if(get_id(i)==id) return i;
    return -1;
}
bool has_entry() const override {return bool(part.edit);}
bool changed_by_direct_pick() const override {return (picking && *picking);}
void changed251(Part251& p) override {
    if(&p!=&part) return;
    // A change handler may destroy the adapter or open a nested selection.
    if(!picking) picking=std::make_shared<bool>(false);
    auto flag=picking;
    bool prior=*flag;
    *flag=!p.typing;
    signal_changed();
    *flag=prior;
}
void insert_separator(int pos,const OUString&) override {
    if(pos<0 || pos>get_count()) pos=get_count();
    auto& cuts=part.combo->cuts;
    if(std::find(cuts.begin(),cuts.end(),pos)==cuts.end()) cuts.push_back(pos);
    part.invalidateOptions251();
}
struct ComboMenu251 {
    Peer251* peer;
    std::weak_ptr<PopupState251> life;
};
std::map<OUString,ComboMenu251> itemMenus251;
void set_item_menu(const OUString& id,weld::Menu* menu) override {
    auto& wire=part.combo->wire;
    if(!menu) itemMenus251.erase(id);
    else {
        auto* peer=dynamic_cast<Peer251*>(menu);
        if(!peer) fail251(model->file,part.id,__func__);
        itemMenus251[id]={peer,peer->life251()};
    }
    part.invalidateOptions251();
    wire.owner=this;
    wire.menu=[](void* owner,int index,unsigned long window,int x,int y)->int {
        auto& self=*static_cast<OwnedComboBox251*>(owner);
        try {
            auto it=self.itemMenus251.find(self.get_id(index));
            if(it==self.itemMenus251.end() || it->second.life.expired()) return 0;
            if(window) it->second.peer->openPopup251(window,x,y,[]{});
            return 1;
        } catch(...) {return -1;}
    };
}
std::unique_ptr<Surface251> comboImage251;
void set_custom_renderer(bool on) override {
    auto& wire=part.combo->wire;
    part.invalidateOptions251();
    wire.owner=this;
    if(!on) {wire.render=nullptr;comboImage251.reset();return;}
    wire.render=[](void* owner,int index,int selected)->canvas251* {
        auto& self=*static_cast<OwnedComboBox251*>(owner);
        try {
            VclPtrInstance<VirtualDevice> device;
            auto size=self.signal_custom_get_size(*device);
            if(size.Width()<=0 || size.Height()<=0 || size.Width()>4096 || size.Height()>4096 ||
               !device->SetOutputSizePixel(size)) return nullptr;
            self.signal_custom_render(*device,tools::Rectangle(Point(),size),selected,self.get_id(index));
            if(!self.comboImage251) self.comboImage251=std::make_unique<Surface251>();
            auto& surface=*self.comboImage251;
            surface.update(device->GetBitmap(Point(),size));
            if(!surface.prepare(layout251{})) return nullptr;
            return &surface.callbacks;
        } catch(...) {return nullptr;}
    };
}
