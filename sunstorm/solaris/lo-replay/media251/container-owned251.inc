std::shared_ptr<FormModel251> containerModel251() const override {return model;}
Part251& child251(weld::Widget& widget) const {
    auto* peer=dynamic_cast<Peer251*>(&widget);
    if(peer && peer->formModel251() &&
       peer->formModel251()->fragmentChild251(model.get(),part,*peer->part251()) &&
       !peer->part251()->detached) return *peer->part251();
    if(peer) for(auto& child:model->parts)
        if(&child==peer->part251() && child.logicalParent==&part) return child;
    fail251(model->file,part.id,__func__);
}
void move(weld::Widget* widget,weld::Container* parent) override {
    auto* item=dynamic_cast<Peer251*>(widget);
    if(item && item->formModel251() &&
       item->formModel251()->fragmentChild251(model.get(),part,*item->part251())) {
        if(parent) {
            auto* target=dynamic_cast<Peer251*>(parent);
            if(!target || target->part251()!=&part || target->formModel251()!=model.get())
                fail251(model->file,part.id,"fragment destination");
        }
        auto& row=*item->part251();
        if(row.detached!=(parent==nullptr)) {
            row.detached=!parent;
            model->layoutChanged251();
        }
        return;
    }
    if(!parent && item && item->detachPage251(model.get(),&part)) return;
    if(!item) fail251(model->file,part.id,__func__);
    auto* peer=dynamic_cast<Peer251*>(parent);
    if(peer && peer->formModel251() && peer->formModel251()!=model.get()) {
        auto* other=peer->formModel251();
        if(item->formModel251()==model.get() && other->file==u"svt/ui/interimparent.ui" &&
           other->lendPopup251(*peer->part251(),model,part,*item->part251(),true)) return;
        if(item->formModel251()==other && model->file==u"svt/ui/interimparent.ui" &&
           model->lendPopup251(part,part.content.lock(),*peer->part251(),*item->part251(),false)) return;
        fail251(model->file,part.id,"cross-builder move");
    }
    Part251* found=nullptr;
    if(item) for(auto& row:model->parts) if(item->part251()==&row && (row.detached || row.logicalParent==&part)) found=&row;
    if(!found) fail251(model->file,part.id,__func__);
    auto& child=*found;
    Part251* target=nullptr;
    if(parent) {
        if(peer) for(auto& row:model->parts) if(&row==peer->part251()) target=&row;
        if(!target) fail251(model->file,part.id,__func__);
        for(auto* node=target;node;node=node->logicalParent)
            if(node==&child) fail251(model->file,part.id,"cyclic move");
    }
    child.logicalParent=target;
    child.detached=!target;
    // Moving a flattened container also moves every descendant whose
    // nearest materialized ancestor used to be above that container.
    for(auto& row:model->parts) {
        auto* nearest=row.logicalParent;
        while(nearest && nearest->kind<0) nearest=nearest->logicalParent;
        row.parent=nearest;
    }
    child.order=model->nextOrder++;
    model->layoutChanged251();
}
