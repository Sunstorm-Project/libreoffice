body.append('Commands251& commands() const {return *part.commands;}')
menu=k=='Menu'
button=k=='MenuButton'
toolbar=k=='Toolbar'
pref='' if menu else 'item_'
for prop,field,ty,default in [('label','label','OUString','OUString()'),('sensitive','enabled','bool','false'),('active','active','bool','false'),('visible','visible','bool','false'),('tooltip_text','tip','OUString','OUString()'),('help_id','help','OUString','OUString()')]:
    if button and prop in ['tooltip_text','help_id']:continue
    param='bool' if ty=='bool' else 'const OUString&'
    suffix=('item_' if menu and prop=='help_id' else pref)+prop
    body.append(f'''void set_{suffix}(const OUString& id,{param} v) override {{
        if(auto* e=commands().find(id)) {{{{e->{field}=v;if(e->art) e->redraw=true;}}}}
    }}''')
    if (menu and prop in ('active','sensitive','label')) or (button and prop=='label') or (toolbar and prop in ('active','visible','sensitive','tooltip_text')):
        body.append(f'''{ty} get_{suffix}(const OUString& id) const override {{
            auto* e=commands().find(id);return e?e->{field}:{default};
        }}''')
body.append('''void insert_separator(int i,const OUString& id) override {
    commands().add(i,id,{},1);
}''')
if not toolbar:
    method='insert' if menu else 'insert_item'
    remove='remove' if menu else 'remove_item'
    extra='const css::uno::Reference<css::graphic::XGraphic>& graphic,' if menu else ''
    graphic_code='else if(graphic.is()) row.setArt({},::Image(graphic).GetBitmap());' if menu else ''
    arg='graphic,' if menu else ''
    body.append(f'''void {method}(int i,const OUString& id,const OUString& label,const OUString* icon,VirtualDevice* image,{extra}TriState check) override {{
        auto& row=commands().add(i,id,label,check==TRISTATE_INDET?0:check==TRISTATE_TRUE?2:3);
        if(icon && !icon->isEmpty()) row.setArt(*icon,{{}});
        else if(image) row.setArt({{}},image->GetBitmap(Point(),image->GetOutputSize()));
        {graphic_code}
    }}
    void clear() override {{commands().entries.clear();}}
    void {remove}(const OUString& id) override {{commands().erase(id);}}''')
if menu:
    body.append('''
    int n_children() const override {return int(commands().entries.size());}
    OUString get_id(int i) const override {
        auto* e=commands().at(i);return e?e->id:OUString();
    }
    OUString popup_at_rect(Widget* parent,const tools::Rectangle& r,Placement place) override {
        if(std::none_of(commands().entries.begin(),commands().entries.end(),[](auto& e){return e.visible && e.kind!=1;})) return {};
        int x=place==Placement::End?r.Right():r.Left(),y=place==Placement::End?r.Top():r.Bottom();
        unsigned long window=model->handle();
        int args[3]={-1};
        if(auto* peer=dynamic_cast<Peer251*>(parent);peer && peer->part251()->operate(ANCHOR251,args))
            window=static_cast<unsigned int>(args[0]);
        auto token=life251();int i=showCommands251(window,x,y);
        if(token.expired()) return {};
        if(!commands().choose(i)) return {};
        OUString id=commands().selectedId;signal_activate(id);return id;
    }
''')
elif button:
    body.append(P('button-popup251.inc').read_text())
else:
    body.append('''void insert_item(int i,const OUString& id) override {commands().add(i,id,{},0);}
    int get_n_items() const override {return int(commands().entries.size());}
    OUString get_item_ident(int i) const override {
        auto* e=commands().at(i);return e?e->id:OUString();
    }
    void set_item_ident(int i,const OUString& id) override {
        if(auto* e=commands().at(i)) e->id=id;
    }
    void set_item_label(int i,const OUString& text) override {set_item_label(get_item_ident(i),text);}
    void set_item_tooltip_text(int i,const OUString& text) override {set_item_tooltip_text(get_item_ident(i),text);}
''')
if toolbar:
    body.append(P('toolbar-owned251.inc').read_text())

    body.append(P('toolbar-popup251.inc').read_text())
if menu or button:
    body.append('''std::shared_ptr<PopupState251> cancelPopup251;
    void closePopup251() override {if(cancelPopup251) cancelPopup251->cancelled=1;}
    int showCommands251(unsigned long window,int x,int y) {
        using Popup=int(*)(unsigned long,int,int,command251*,int,int*);
        static auto fn=model->plugin()?reinterpret_cast<Popup>(dlsym(model->plugin(),"sst251_popup_v6")):nullptr;
        auto keep=part.commands;
        if(!fn || !keep->pack()) fail251(model->file,part.id,__func__);
        auto cancel=cancelPopup251=std::make_shared<PopupState251>();
        return fn(window,x,y,keep->wire.data(),keep->wire.size(),&cancel->cancelled);
    }''')
if menu:
    body.append('''void openPopup251(unsigned long window,int x,int y,std::function<void()> closed) override {
        auto token=life251();
        int index=showCommands251(window,x,y);
        closed();
        if(!token.expired() && commands().choose(index)) {auto id=commands().selectedId;signal_activate(id);}
    }''')
