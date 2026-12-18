// Controllers can request a target before Xt realizes the widget. Keep the
// listener object across runs, but scope each registration to its live XID.
#include <unx/X11_selection.hxx>
#include <cstdio>
namespace {
class WidgetDrop251 final : public x11::X11DropTarget {
    rtl::Reference<x11::SelectionManager> manager;
    ::Window window=0;
public:
    WidgetDrop251() {setActive(true);}
    ~WidgetDrop251() override {detach();}
    bool attach(::Window id) {
        if(window) return window==id;
        if(!id) return false;
        manager=&x11::SelectionManager::get();
        manager->initialize();
        if(!manager->getDisplay()) {manager.clear();return false;}
        manager->registerDropTarget(id,this);
        window=id;
        return true;
    }
    void detach() noexcept {
        if(!window) return;
        auto id=window;
        window=0;
        auto hold=manager;
        manager.clear();
        try {hold->deregisterDropTarget(id);}
        catch(...) {std::fprintf(stderr,"Motif drop target deregistration failed\n");}
    }
    bool dispatch(XEvent* e) {
        if(!window || e->type!=ClientMessage || e->xclient.window!=window) return false;
        rtl::Reference<WidgetDrop251> self(this);
        auto hold=manager;
        return hold->handleEvent(e);
    }
};
}
extern "C" __attribute__((visibility("default")))
css::datatransfer::dnd::XDropTarget* sst251_drop_target_v1(void** target) noexcept {
    try {
        auto* value=new WidgetDrop251;
        value->acquire();
        *target=value;
        return value;
    } catch(...) {return nullptr;}
}
extern "C" int bind_drop251(void* target,unsigned long window) noexcept {
    try {
        auto* value=static_cast<WidgetDrop251*>(target);
        if(window) return value->attach(window);
        value->detach();
        return 1;
    } catch(...) {return 0;}
}
extern "C" int dispatch_drop251(void* target,XEvent* event) noexcept {
    try {return static_cast<WidgetDrop251*>(target)->dispatch(event);}
    catch(...) {std::fprintf(stderr,"Motif drop event failed\n");return 0;}
}
extern "C" __attribute__((visibility("default")))
css::datatransfer::dnd::XDragSource* sst251_drag_source_v1() noexcept {
    try {
        auto& manager=x11::SelectionManager::get();
        manager.initialize();
        if(!manager.getDisplay()) return nullptr;
        manager.acquire();
        return &manager;
    } catch(...) {return nullptr;}
}
