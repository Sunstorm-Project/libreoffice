// SPDX-License-Identifier: MPL-2.0
#include "toolbar-source251.hxx"
#include <sfx2/frame.hxx>
#include <sfx2/viewfrm.hxx>
#include <sfx2/objsh.hxx>
#include <svx/svxids.hrc>
#include <svx/drawitem.hxx>
#include <svx/xlncapit.hxx>
#include <svx/xlndsit.hxx>
#include <svx/xlnstit.hxx>
#include <svx/xlnedit.hxx>
#include <svx/xtable.hxx>
#include <sfx2/ctrlitem.hxx>
#include <sfx2/bindings.hxx>
#include <sfx2/msg.hxx>
#include <sfx2/msgpool.hxx>
#include <svl/eitem.hxx>
#include <editeng/wghtitem.hxx>
#include <editeng/postitem.hxx>
#include <editeng/crossedoutitem.hxx>
#include <editeng/udlnitem.hxx>

// Match the menu host, including when the desktop has another active
// document. Reject ambiguous hosts instead of guessing which view to edit.
static SfxViewFrame* toolbarView251(void* key) {
    auto* host=static_cast<MenuBarWindow*>(key)->ImplGetFrame();
    if(!host) return {};
    SfxViewFrame* owner=nullptr;
    for(auto* view=SfxViewFrame::GetFirst();view;view=SfxViewFrame::GetNext(*view)) {
        if(view->GetWindow().ImplGetFrame()!=host) continue;
        if(owner) return {};
        owner=view;
    }
    return owner;
}

static ToolbarFrame251 toolbarSource251(void* key,LineCatalog251* request) {
    auto* owner=toolbarView251(key);
    if(!owner) return {};
    auto frame=owner->GetFrame().GetFrameInterface();
    if(!frame.is() || !request) return frame;
    auto* doc=owner->GetObjectShell();
    if(!doc) return {};
    // As in SvxLineBox and SvxLineEndWindow, use the document lists,
    // which include stock entries even before a shape uses a style.
    // Fetch only names on open. Resolve geometry again by name on Apply.
    using Kind=LineCatalog251::Kind;
    auto& query=*request;
    if(query.kind==Kind::Dash) {
        const auto* item=doc->GetItem(SID_DASH_LIST);
        if(!item || !item->GetDashList().is()) return {};
        auto list=item->GetDashList();
        const auto count=list->Count();
        for(tools::Long i=0;i<count;++i) {
            const auto* entry=list->GetDash(i);
            if(!entry || entry->GetName().isEmpty()) continue;
            if(query.selected.isEmpty()) query.names.push_back(entry->GetName());
            else if(query.selected==entry->GetName()) {
                const auto& dash=entry->GetDash();
                auto style=dash.GetDashStyle();
                bool square=style==css::drawing::DashStyle_RECT ||
                            style==css::drawing::DashStyle_RECTRELATIVE;
                XLineCapItem cap(square?css::drawing::LineCap_BUTT:css::drawing::LineCap_ROUND);
                if(!XLineDashItem(query.selected,dash).QueryValue(query.value) ||
                   !cap.QueryValue(query.cap)) return {};
                return frame;
            }
        }
    } else {
        const auto* item=doc->GetItem(SID_LINEEND_LIST);
        if(!item || !item->GetLineEndList().is()) return {};
        auto list=item->GetLineEndList();
        const auto count=list->Count();
        for(tools::Long i=0;i<count;++i) {
            const auto* entry=list->GetLineEnd(i);
            if(!entry || entry->GetName().isEmpty()) continue;
            if(query.selected.isEmpty()) query.names.push_back(entry->GetName());
            else if(query.selected==entry->GetName()) {
                const auto& shape=entry->GetLineEnd();
                bool ok=query.kind==Kind::Start?
                    XLineStartItem(query.selected,shape).QueryValue(query.value):
                    XLineEndItem(query.selected,shape).QueryValue(query.value);
                if(!ok) return {};
                return frame;
            }
        }
    }
    if(!query.selected.isEmpty() || query.names.empty()) return {};
    return frame;
}

namespace {
class ToolListener251 final : public SfxControllerItem {
    void* gadget;
    PaintState251 paint;
    int enabled=-1;
    bool down=false;
public:
    ToolListener251(void* w,PaintState251 update):gadget(w),paint(update) {}
    void StateChangedAtToolBoxControl(sal_uInt16,SfxItemState state,const SfxPoolItem* item) override {
        bool available=state!=SfxItemState::DISABLED;
        bool pressed=false;
        if(state>=SfxItemState::DEFAULT && item) {
            if(auto* flag=dynamic_cast<const SfxBoolItem*>(item)) pressed=flag->GetValue();
            else if(auto* weight=dynamic_cast<const SvxWeightItem*>(item))
                pressed=weight->GetWeight()>=WEIGHT_BOLD;
            else if(auto* posture=dynamic_cast<const SvxPostureItem*>(item))
                pressed=posture->GetPosture()!=ITALIC_NONE;
            else if(auto* strike=dynamic_cast<const SvxCrossedOutItem*>(item))
                pressed=strike->GetStrikeout()!=STRIKEOUT_NONE;
            else if(auto* line=dynamic_cast<const SvxTextLineItem*>(item))
                pressed=line->GetLineStyle()!=LINESTYLE_NONE;
        }
        if(available==enabled && pressed==down) return;
        enabled=available;
        down=pressed;
        paint(gadget,available,pressed);
    }
};
struct ToolGroup251 final : ToolbarSubscription251 {
    std::vector<std::unique_ptr<ToolListener251>> items;
    bool bound() const override {
        // The SfxBindings destructor unbinds all controllers when a view
        // goes away. Do not retain the view or dereference a dead binding.
        return items.empty() || items.front()->IsBound();
    }
};
}

// Subscribe only to editor state. Do not instantiate popup controllers,
// import filters, external providers or document palettes on panel creation.
static std::unique_ptr<ToolbarSubscription251> listenTools251(void* key,const std::vector<ToolState251>& tools,
                                            PaintState251 paint) {
    auto* view=toolbarView251(key);
    if(!view) return {};
    auto& bindings=view->GetBindings();
    auto& pool=SfxSlotPool::GetSlotPool(view);
    auto observers=std::make_unique<ToolGroup251>();
    observers->items.reserve(tools.size());
    for(const auto& tool:tools) {
        auto url=OUString::createFromAscii(tool.command);
        const auto* slot=pool.GetUnoSlot(url);
        if(!slot) {
            std::fprintf(stderr,"Motif toolbar state has no slot for %s\n",tool.command);
            continue;
        }
        auto observer=std::make_unique<ToolListener251>(tool.gadget,paint);
        observer->Bind(slot->GetSlotId(),&bindings);
        observers->items.push_back(std::move(observer));
    }
    return observers;
}
