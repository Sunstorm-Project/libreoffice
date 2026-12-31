struct Commands251;
struct Peer251;
struct PopupState251;
struct ToolPopup251 {
    Peer251* peer=nullptr;
    std::weak_ptr<PopupState251> life;
    bool open=false,opening=false;
};
struct Command251 {
    OUString id,label,tip,help;
    int kind=0;
    bool visible=true,enabled=true,active=false;
    OString bytes;
    OUString accessible;
    std::unique_ptr<Surface251> art;
    bool mirror=false,redraw=false,dropdown=false;
    std::shared_ptr<Commands251> sub;
    const char* accelerator=nullptr;
    const char* shortcut=nullptr;
    // A toolbar item can move or change its public ID while posted.
    std::shared_ptr<ToolPopup251> popup;
    bool bind251(const FormProperties251& props) {
        const auto& key=property251(props,u"sst-key"_ustr);
        if(key.isEmpty()) return true;
        const auto& mods=property251(props,u"sst-mods"_ustr);
        struct Binding {const char16_t* key; const char16_t* mods; const char* xt; const char* caption;};
        static constexpr Binding bindings[]={
            {u"Delete",u"","<Key>Delete","Delete"},
            {u"Return",u"","<Key>Return","Return"},
            {u"asterisk",u"GDK_CONTROL_MASK","Ctrl<Key>asterisk","Ctrl+*"},
            {u"C",u"GDK_CONTROL_MASK","Ctrl<Key>c","Ctrl+C"},
            {u"Left",u"GDK_CONTROL_MASK","Ctrl<Key>Left","Ctrl+Left"},
            {u"Right",u"GDK_CONTROL_MASK","Ctrl<Key>Right","Ctrl+Right"},
            {u"Up",u"GDK_CONTROL_MASK","Ctrl<Key>Up","Ctrl+Up"},
            {u"Down",u"GDK_CONTROL_MASK","Ctrl<Key>Down","Ctrl+Down"},
            {u"F10",u"GDK_SHIFT_MASK | GDK_CONTROL_MASK","Ctrl Shift<Key>F10","Ctrl+Shift+F10"}
        };
        for(const auto& b:bindings)
            if(std::u16string_view(key)==b.key && std::u16string_view(mods)==b.mods) {
                accelerator=b.xt;shortcut=b.caption;return true;
            }
        return false;
    }
    void setArt(const OUString& name,Bitmap bitmap) {
        redraw=true;
        art.reset();
        if(name.isEmpty() && bitmap.IsEmpty()) return;
        art=std::make_unique<Surface251>();
        art->name=name;
        art->bitmap=std::move(bitmap);
    }
};
struct Commands251 {
    std::vector<Command251> entries;
    std::vector<command251> wire;
    // Xt processes controller callbacks while a popup is posted. A row
    // number from the old tree must never dispatch into a replacement.
    std::weak_ptr<int> posted251;
    void cancelMenu251() {
        if(auto posted=posted251.lock()) *posted=1;
    }
    void trackMenu251(const std::shared_ptr<int>& flag) {
        cancelMenu251();
        posted251=flag;
        for(auto& e:entries) if(e.sub) e.sub->trackMenu251(flag);
    }
    int selected=-1;
    vcl::ImageType size=vcl::ImageType::Small;
    Command251* at(int i) {return i>=0 && size_t(i)<entries.size()?&entries[i]:nullptr;}
    Command251* tool251(const OUString& id) {
        for(auto& e:entries) if(e.id==id) return &e;
        return nullptr;
    }
    int toolIndex251(const std::shared_ptr<ToolPopup251>& link) const {
        if(link) for(size_t i=0;i<entries.size();++i)
            if(entries[i].popup==link) return int(i);
        return -1;
    }
    Command251& add(int i,const OUString& id,const OUString& label,int kind){
        if(!at(i)) i=entries.size();
        return *entries.insert(entries.begin()+i,Command251{id,label,{},{},kind});
    }
    bool read(const MotifNode251& n) {
        const auto& props=n.props;
        int kind=0;
        if(n.type==u"GtkSeparatorMenuItem" || n.type==u"GtkSeparatorToolItem") kind=1;
        else if(n.type==u"GtkCheckMenuItem" || n.type==u"GtkToggleToolButton") kind=2;
        else if(n.type==u"GtkRadioMenuItem" || n.type==u"GtkRadioToolButton") kind=3;
        else if(n.type==u"GtkToolItem" && n.parent && n.parent->type==u"GtkToolbar") kind=4;
        else if(n.type!=u"GtkMenuToolButton" && n.type!=u"GtkMenuItem" && n.type!=u"GtkToolButton" && n.type!=u"GtkImageMenuItem") return false;
        add(-1,n.id,BuilderUtils::convertMnemonicMarkup(property251(props,u"label"_ustr)),kind);
        auto& e=entries.back();
        e.dropdown=n.type==u"GtkMenuToolButton";
        e.visible=property251(props,u"visible"_ustr)!=u"False";
        e.enabled=property251(props,u"sensitive"_ustr)!=u"False";
        e.active=property251(props,u"active"_ustr)==u"True";
        e.accessible=property251(n.atk,u"AtkObject::accessible-name"_ustr);
        const auto& icon=property251(props,u"icon-name"_ustr);
        if(kind==4 && !icon.isEmpty()) return false;
        if(!icon.isEmpty()) e.setArt(icon,{});
        e.tip=property251(props,u"tooltip-text"_ustr);
        return true;
    }
    OUString selectedId;
    int first=0,limit=0;
    bool pack(int start=0) {
        if(entries.size()>size_t(INT_MAX-start)) return false;
        first=start;limit=start+int(entries.size());
        wire.clear();
        for(auto& e:entries) {
            if(e.kind==4) {
                // Keep the Weld command index but leave presentation to the child.
                wire.push_back({"",4,e.visible,e.enabled,0,nullptr,0});
                wire.back().base=first;
                continue;
            }
            auto& text=!e.label.isEmpty()?e.label:!e.tip.isEmpty()?e.tip:e.accessible;
            if(e.visible && e.art && (e.redraw || !e.art->callbacks.width)) {
                layout251 layout{};
                layout.width=layout.height=size==vcl::ImageType::Size32?32:size==vcl::ImageType::Size26?26:16;
                if(!e.art->prepare(layout)) return false;
                e.art->name.clear();
                e.art->fit=true;
                e.art->mirror=e.mirror;
            }
            if(e.visible && e.kind!=1 && !e.art && text.isEmpty()) return false;
            e.bytes=OUStringToOString(text,osl_getThreadTextEncoding());
            if(OStringToOUString(e.bytes,osl_getThreadTextEncoding())!=text) return false;
            wire.push_back({e.bytes.getStr(),e.kind,e.visible,e.enabled,e.active,
                e.art?&e.art->callbacks:nullptr,e.redraw});
            auto& slot=wire.back();
            slot.base=first;slot.accelerator=e.accelerator;slot.shortcut=e.shortcut;
            if(e.sub) {
                if(!e.sub->pack(limit)) return false;
                slot.children=e.sub->wire.data();
                slot.child_count=e.sub->wire.size();
                limit=e.sub->limit;
                if(!slot.child_count) slot.enabled=false;
            }
            if(e.visible) e.redraw=false;
        }
        return true;
    }
    bool contains251(const Commands251* child) const {
        if(this==child) return true;
        for(auto& e:entries) if(e.sub && e.sub->contains251(child)) return true;
        return false;
    }
    // Weld counts top-level rows only, but a controller may identify a
    // nested leaf by name, including one inside an anonymous submenu.
    Commands251* owner251(const OUString& id,size_t& index) {
        for(size_t i=0;i<entries.size();++i)
            if(entries[i].id==id) {index=i;return this;}
        for(auto& e:entries)
            if(e.sub) if(auto* owner=e.sub->owner251(id,index)) return owner;
        return nullptr;
    }
    Command251* find(const OUString& id) {
        size_t i=0;
        auto* owner=owner251(id,i);
        return owner?&owner->entries[i]:nullptr;
    }
    void erase(const OUString& id) {
        size_t i=0;
        if(auto* owner=owner251(id,i))
            owner->entries.erase(owner->entries.begin()+i);
    }
    bool choose(int index) {
        if(index<first || index>=limit) return false;
        if(size_t(index-first)>=entries.size()) {
            for(auto& row:entries) {
                if(!row.sub || !row.enabled || !row.visible || !row.sub->choose(index)) continue;
                selected=-1;selectedId=row.sub->selectedId;return true;
            }
            return false;
        }
        index-=first;
        auto* e=at(index);
        if(!e || e->sub || !e->enabled || !e->visible || e->kind==1 || e->kind==4) return false;
        selected=index;selectedId=e->id;
        if(e->kind==2) e->active=!e->active;
        if(e->kind==3) {
            for(int i=index-1;i>=0 && entries[i].kind==3;--i) entries[i].active=false;
            for(int i=index+1;i<int(entries.size()) && entries[i].kind==3;++i) entries[i].active=false;
            e->active=true;
        }
        return true;
    }
};
