struct PopupLink {
    Peer251* peer=nullptr;
    std::weak_ptr<PopupState251> life;
    bool open=false,opening=false;
};
std::map<OUString,PopupLink> links251;
void bindPopup251(const OUString& id,Peer251* peer) {
    if(!commands().find(id)) fail251(model->file,part.id,__func__);
    auto& link=links251[id];
    if(link.open && !link.opening && !link.life.expired() && link.peer!=peer) fail251(model->file,part.id,__func__);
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
    auto it=links251.find(id);
    return it!=links251.end() && it->second.open && (it->second.opening || !it->second.life.expired());
}
void set_menu_item_active(const OUString& name,bool active) override {
    OUString id=name;
    auto& link=links251[id];
    if(link.opening) {link.open=active;return;}
    if(link.life.expired()) link.open=false;
    if(active==link.open) return;
    if(!active) {link.peer->closePopup251();return;}
    auto token=life251();
    link.open=link.opening=true;
    signal_toggle_menu(id);
    if(token.expired()) return;
    link.opening=false;
    if(!link.open || link.life.expired()) {link.open=false;return;}
    auto* item=commands().find(id);
    int args[3]={item?int(item-commands().entries.data()):-1};
    if(!item || !part.operate(ANCHOR251,args)) fail251(model->file,part.id,__func__);
    link.peer->openPopup251(static_cast<unsigned int>(args[0]),0,args[2],[this,token,id]{
        if(token.expired()) return;
        links251[id].open=false;
        signal_toggle_menu(id);
    });
}
void changed251(Part251& p) override {
    if(&p!=&part) return;
    auto& item=commands().entries[commands().selected];
    auto id=item.id;
    auto it=links251.find(id);
    if(item.dropdown || (it!=links251.end() && !it->second.life.expired()))
        set_menu_item_active(id,!get_menu_item_active(id));
    else signal_clicked(id);
}
