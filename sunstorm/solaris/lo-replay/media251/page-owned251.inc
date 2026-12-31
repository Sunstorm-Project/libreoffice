

bool pageHost251() const {
    if(part.type==u"WizardPage" || part.kind==PAGE251) return true;
    // An empty container can host a controller-built panel. The outer
    // dialog still owns the event loop and the native widget hierarchy.
    return part.logicalParent && (part.type==u"GtkBox" || part.type==u"GtkGrid" ||
           part.type==u"GtkFrame") && model->children251(part).empty();
}
std::shared_ptr<FormModel251> pageModel251() const {return model;}
Part251& pagePart251() {return part;}
