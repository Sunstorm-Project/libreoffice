// The selection manager owns the listener until the operation finishes.
// The originating view may have been destroyed by a drop handler.
class DragListener251 final : public cppu::WeakImplHelper<css::datatransfer::dnd::XDragSourceListener> {
    css::uno::Reference<css::datatransfer::dnd::XDragSourceListener> destination;
    TreeView* tree;
    std::weak_ptr<PopupState251> life;
    static inline DragListener251* active=nullptr;
    void clear() {
        SolarMutexGuard guard;
        if(active==this) active=nullptr;
    }
public:
    DragListener251(TransferDataContainer* item,TreeView* view,std::weak_ptr<PopupState251> token):
        destination(item),tree(view),life(token) {}
    ~DragListener251() override {clear();}
    bool claim() {
        SolarMutexGuard guard;
        if(active) return false;
        active=this;return true;
    }
    static TreeView* source() {
        SolarMutexGuard guard;
        return active && !active->life.expired()?active->tree:nullptr;
    }
    void SAL_CALL dragDropEnd(const css::datatransfer::dnd::DragSourceDropEvent& e) override {
        clear();destination->dragDropEnd(e);
    }
    void SAL_CALL disposing(const css::lang::EventObject& e) override {clear();destination->disposing(e);}
    void SAL_CALL dragEnter(const css::datatransfer::dnd::DragSourceDragEvent& e) override {destination->dragEnter(e);}
    void SAL_CALL dragOver(const css::datatransfer::dnd::DragSourceDragEvent& e) override {destination->dragOver(e);}
    void SAL_CALL dragExit(const css::datatransfer::dnd::DragSourceEvent& e) override {destination->dragExit(e);}
    void SAL_CALL dropActionChanged(const css::datatransfer::dnd::DragSourceDragEvent& e) override {destination->dropActionChanged(e);}
};
