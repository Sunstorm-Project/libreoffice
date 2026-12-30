struct Command251 {
    OUString id,label,tip,help;
    int kind=0;
    bool visible=true,enabled=true,active=false;
    OString bytes;
    OUString accessible;
    std::unique_ptr<Surface251> art;
    bool mirror=false,redraw=false,dropdown=false;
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
    int selected=-1;
    vcl::ImageType size=vcl::ImageType::Small;
    Command251* at(int i) {return i>=0 && size_t(i)<entries.size()?&entries[i]:nullptr;}
    Command251* find(const OUString& id){
        for(auto& e:entries) if(e.id==id) return &e;
        return nullptr;
    }
    void erase(const OUString& id){
        if(auto* p=find(id)) entries.erase(entries.begin()+(p-entries.data()));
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
    bool pack() {
        wire.clear();
        for(auto& e:entries) {
            if(e.kind==4) {
                // Keep the Weld command index but leave presentation to the child.
                wire.push_back({"",4,e.visible,e.enabled,0,nullptr,0});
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
            if(e.visible) e.redraw=false;
        }
        return true;
    }
    bool choose(int index) {
        auto* e=at(index);
        if(!e || !e->enabled || !e->visible || e->kind==1 || e->kind==4) return false;
        selected=index;
        if(e->kind==2) e->active=!e->active;
        if(e->kind==3) {
            for(int i=index-1;i>=0 && entries[i].kind==3;--i) entries[i].active=false;
            for(int i=index+1;i<int(entries.size()) && entries[i].kind==3;++i) entries[i].active=false;
            e->active=true;
        }
        return true;
    }
};
