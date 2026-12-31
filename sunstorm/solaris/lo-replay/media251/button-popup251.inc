Peer251* popupPeer251=nullptr;
std::weak_ptr<PopupState251> popupLife251;
void set_popover(weld::Widget* popup) override {
    auto* peer=dynamic_cast<Peer251*>(popup);
    if(popup && (!peer || !dynamic_cast<weld::Popover*>(popup))) fail251(model->file,part.id,__func__);
    if(popupPeer251==peer && (!peer || !popupLife251.expired())) return;
    auto token=life251();
    auto nextLife=peer?peer->life251():std::weak_ptr<PopupState251>();
    if(part.active) do_set_active(false);
    if(token.expired() || (peer && nextLife.expired())) return;
    popupPeer251=peer;
    popupLife251=nextLife;
}
bool get_active() const override {return part.active;}
void do_set_active(bool on) override {
    if(part.active==on) return;
    if(!on) {
        if(!popupLife251.expired()) popupPeer251->closePopup251();
        else {closePopup251();part.active=false;signal_toggled();}
        return;
    }
    int args[3]={-1};
    if(!part.operate(ANCHOR251,args)) fail251(model->file,part.id,__func__);
    auto token=life251();
    part.active=true;
    if(!popupLife251.expired()) {
        popupPeer251->openPopup251(static_cast<unsigned int>(args[0]),0,args[2],[this,token]{
            if(!token.expired()) {part.active=false;signal_toggled();}
        });
        if(!token.expired() && part.active) signal_toggled();
    } else {
        // Controllers can populate the menu from the opening notification.
        signal_toggled();
        if(token.expired() || !part.active) return;
        int index=showCommands251(static_cast<unsigned int>(args[0]),0,args[2]);
        if(token.expired() || !part.active) return;
        bool picked=commands().choose(index);
        OUString id=picked?commands().selectedId:OUString();
        part.active=false;
        signal_toggled();
        if(picked && !token.expired()) signal_selected(id);
    }
}
void changed251(Part251& p) override {
    if(&p==&part) do_set_active(!get_active());
}
