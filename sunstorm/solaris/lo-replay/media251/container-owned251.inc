Part251& child251(weld::Widget& widget) const {
    auto* peer=dynamic_cast<Peer251*>(&widget);
    if(peer) for(auto& child:model->parts)
        if(&child==peer->part251() && child.logicalParent==&part) return child;
    fail251(model->file,part.id,__func__);
}
void move(weld::Widget* widget,weld::Container* parent) override {
    auto* item=dynamic_cast<Peer251*>(widget);
    if(!parent && item && item->detachPage251(model.get(),&part)) return;
    if(!item || model->running) fail251(model->file,part.id,__func__);
    Part251* found=nullptr;
    if(item) for(auto& row:model->parts) if(item->part251()==&row && (row.detached || row.logicalParent==&part)) found=&row;
    if(!found) fail251(model->file,part.id,__func__);
    auto& child=*found;
    auto* peer=dynamic_cast<Peer251*>(parent);
    Part251* target=nullptr;
    if(parent) {
        if(peer) for(auto& row:model->parts) if(&row==peer->part251()) target=&row;
        if(!target) fail251(model->file,part.id,__func__);
        for(auto* node=target;node;node=node->logicalParent)
            if(node==&child) fail251(model->file,part.id,"cyclic move");
    }
    child.logicalParent=target;
    child.detached=!target;
    child.parent=target;
    while(child.parent && child.parent->kind<0) child.parent=child.parent->parent;
    child.order=model->nextOrder++;
}
