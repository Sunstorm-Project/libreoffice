#pragma once
#include <functional>
#include <utility>
#include <messagedialog.hxx>

// Owned by MessageDialog like the ordinary VclVBox. No process-wide table,
// no changes to the upstream class layout and no strong reference to the owner.
class DeferredMessage251 final : public VclVBox {
    std::function<void()> build;
    VclMessageType type;
public:
    DeferredMessage251(vcl::Window* parent,VclMessageType kind,std::function<void()> fn)
        : VclVBox(parent),build(std::move(fn)),type(kind) {}
    void materialize() {
        if (!build) return;
        auto fn=std::exchange(build,{});
        fn();
    }
    int motifKind() const {
        switch(type) {
            case VclMessageType::Warning: return 1;
            case VclMessageType::Question: return 2;
            case VclMessageType::Error: return 3;
            case VclMessageType::Info: return 4;
            default: return 0;
        }
    }
    bool pending() const { return bool(build); }
};
inline void materialize251(Dialog* dialog) {
    if (auto* message=dynamic_cast<MessageDialog*>(dialog))
        if (auto* area=dynamic_cast<DeferredMessage251*>(message->get_message_area()))
            area->materialize();
}
