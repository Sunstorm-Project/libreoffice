Peer251* popupPeer251=nullptr;
std::weak_ptr<PopupState251> popupLife251;
void set_popover(weld::Widget* popup) override {
    if(part.ops.handle && part.kind!=PUSH251) fail251(model->file,part.id,__func__);
    auto* peer=dynamic_cast<Peer251*>(popup);
    if(popup && (!peer || !dynamic_cast<weld::Popover*>(popup))) fail251(model->file,part.id,__func__);
    if(part.active && popupPeer251!=peer) do_set_active(false);
    popupPeer251=peer;
    popupLife251=peer?peer->life251():std::weak_ptr<PopupState251>();
    if(!part.ops.handle) part.kind=popup?PUSH251:MENU251;
}
bool get_active() const override {return part.active;}
void do_set_active(bool on) override {
    if(part.active==on) return;
    if(!on) {
        if(!popupLife251.expired()) popupPeer251->closePopup251();
        else {closePopup251();part.active=false;}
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
        int index=showCommands251(static_cast<unsigned int>(args[0]),0,args[2]);
        if(token.expired()) return;
        part.active=false;
        if(commands().choose(index)) {auto id=commands().entries[index].id;signal_selected(id);}
    }
}
void changed251(Part251& p) override {
    if(&p!=&part) return;
    if(part.kind==PUSH251) {do_set_active(!get_active());return;}
    auto id=commands().entries[commands().selected].id;
    signal_selected(id);
}
