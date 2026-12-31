void bindPopup251(const OUString& id,Peer251* peer) {
    auto* item=commands().tool251(id);
    if(!item) fail251(model->file,part.id,__func__);
    if(!item->popup) item->popup=std::make_shared<ToolPopup251>();
    auto& link=*item->popup;
    if(link.open && !link.opening && !link.life.expired() && link.peer!=peer)
        fail251(model->file,part.id,__func__);
    link.peer=peer;
    link.life=peer?peer->life251():std::weak_ptr<PopupState251>();
    if(!peer) link.open=false;
}
void set_item_menu(const OUString& id,weld::Menu* menu) override {
    auto* peer=dynamic_cast<Peer251*>(menu);
    if(menu && !peer) fail251(model->file,part.id,__func__);
    bindPopup251(id,peer);
}
void set_item_popover(const OUString& id,weld::Widget* popup) override {
    auto* peer=dynamic_cast<Peer251*>(popup);
    if(popup && (!peer || !dynamic_cast<weld::Popover*>(popup))) fail251(model->file,part.id,__func__);
    bindPopup251(id,peer);
}
bool get_menu_item_active(const OUString& id) const override {
    auto* item=commands().tool251(id);
    return item && item->popup && item->popup->open &&
           (item->popup->opening || !item->popup->life.expired());
}
void set_menu_item_active(const OUString& name,bool active) override {
    auto* item=commands().tool251(name);
    if(!item) fail251(model->file,part.id,__func__);
    if(!item->popup) {
        if(!active) return;
        item->popup=std::make_shared<ToolPopup251>();
    }
    auto link=item->popup;
    if(link->opening) {link->open=active;return;}
    if(link->life.expired()) link->open=false;
    if(active==link->open) return;
    if(!active) {link->peer->closePopup251();return;}
    auto token=life251();
    OUString id=name;
    link->open=link->opening=true;
    signal_toggle_menu(id);
    link->opening=false;
    if(token.expired() || !link->open || link->life.expired()) {link->open=false;return;}
    // The opening callback can insert, rename or remove items. Never
    // retain a vector element or an old row index across that callback.
    int args[3]={commands().toolIndex251(link)};
    if(args[0]<0) {link->open=false;return;}
    if(!part.operate(ANCHOR251,args)) fail251(model->file,part.id,__func__);
    link->peer->openPopup251(static_cast<unsigned int>(args[0]),0,args[2],[this,token,link]{
        link->open=false;
        if(token.expired()) return;
        if(auto* current=commands().at(commands().toolIndex251(link))) {
            OUString currentId=current->id;
            signal_toggle_menu(currentId);
        }
    });
}
void changed251(Part251& p) override {
    if(&p!=&part) return;
    OUString id=commands().selectedId;
    // A nested cascade selection is a leaf command, never a toolbar index.
    auto* item=commands().at(commands().selected);
    if(item && (item->dropdown || (item->popup && !item->popup->life.expired())))
        set_menu_item_active(id,!get_menu_item_active(id));
    else signal_clicked(id);
}
