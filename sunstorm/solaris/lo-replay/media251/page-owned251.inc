

bool pageHost251() const {
    if(part.type==u"WizardPage" || part.kind==PAGE251) return true;
    // An empty container can host a controller-built panel. The outer
    // dialog still owns the event loop and the native widget hierarchy.
    return part.logicalParent && (part.type==u"GtkBox" || part.type==u"GtkGrid" ||
           part.type==u"GtkFrame") && model->children251(part).empty();
}
// SfxTabPage removes its root from weld_parent() before releasing the
// builder. That root belongs to the inner model, never the parent's rows.
bool detachPage251(FormModel251* owner,Part251* slot) override {
    if(part.logicalParent || !slot || model->pageHost!=slot ||
       model->pageOwner.lock().get()!=owner) return false;
    // During Area sizing the next page may already occupy the same slot.
    if(slot->content.lock()==model) {
        slot->content.reset();
        owner->requestMount251();
    }
    model->pageHost=nullptr;
    model->pageOwner.reset();
    return true;
}
