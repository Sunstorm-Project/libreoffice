// SPDX-License-Identifier: MPL-2.0
#include "toolbar-source251.hxx"
#include <algorithm>
#include <string_view>
#include <sfx2/frame.hxx>
#include <sfx2/viewfrm.hxx>
#include <sfx2/objsh.hxx>
#include <sfx2/classificationhelper.hxx>
#include <com/sun/star/document/XDocumentProperties.hpp>
#include <com/sun/star/beans/XPropertyContainer.hpp>
#include <svx/svxids.hrc>
#include <svx/zoomslideritem.hxx>
#include <avmedia/mediaitem.hxx>
#include <sfx2/dispatch.hxx>
#include <svl/ctloptions.hxx>
#include <svl/intitem.hxx>
#include <svl/itemset.hxx>
#include <svl/stritem.hxx>
#include <sfx2/sfxsids.hrc>
#include <svl/srchitem.hxx>
#include <i18nutil/transliteration.hxx>
#include <comphelper/propertysequence.hxx>
#include <comphelper/dispatchcommand.hxx>
#include <com/sun/star/util/SearchAlgorithms.hpp>
#include <com/sun/star/util/SearchAlgorithms2.hpp>
#include <osl/thread.h>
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
#include <officecfg/Office/Common.hxx>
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
    if(query.kind==Kind::Enabled) {
        auto* slot=SfxSlotPool::GetSlotPool(owner).GetUnoSlot(query.selected);
        if(!slot) return {};
        std::unique_ptr<SfxPoolItem> state;
        auto status=owner->GetBindings().QueryState(slot->GetSlotId(),state);
        query.value<<=(status!=SfxItemState::DISABLED && status!=SfxItemState::UNKNOWN);
        return frame;
    }
    if(query.kind==Kind::Characters) {
        // Preserve the character/font pairs, including non-BMP symbols.
        using namespace officecfg::Office::Common;
        auto add=[&](const auto& chars,const auto& fonts) {
            for(sal_Int32 i=0;i<std::min(chars.getLength(),fonts.getLength());++i) {
                if(chars[i].isEmpty()) continue;
                query.names.push_back(chars[i]);
                query.names.push_back(fonts[i]);
            }
        };
        add(RecentCharacters::RecentCharacterList::get(),RecentCharacters::RecentCharacterFontList::get());
        query.value<<=sal_Int32(query.names.size()/2);
        add(FavoriteCharacters::FavoriteCharacterList::get(),FavoriteCharacters::FavoriteCharacterFontList::get());
        return frame;
    }
    if(query.kind==Kind::Underline || query.kind==Kind::Bullets) {
        bool underline=query.kind==Kind::Underline;
        auto url=underline?u".uno:Underline"_ustr:u".uno:DocumentBulletList"_ustr;
        auto* slot=SfxSlotPool::GetSlotPool(owner).GetUnoSlot(url);
        if(!slot) return {};
        std::unique_ptr<SfxPoolItem> state;
        auto status=owner->GetBindings().QueryState(slot->GetSlotId(),state);
        if(status==SfxItemState::DISABLED) return {};
        if(underline) {
            auto* line=dynamic_cast<const SvxUnderlineItem*>(state.get());
            Color color=line?line->GetColor():COL_AUTO;
            query.value<<=color;
            query.cap<<=(color.GetAlpha()==255);
        } else if(!state || !state->QueryValue(query.value)) return {};
        return frame;
    }
    if(query.kind==Kind::Undo || query.kind==Kind::Redo) {
        // Requests for action descriptions can walk the whole undo stack.
        // Only the secondary button asks, never the normal Undo binding.
        auto command=query.kind==Kind::Undo?u".uno:GetUndoStrings"_ustr:u".uno:GetRedoStrings"_ustr;
        auto* slot=SfxSlotPool::GetSlotPool(owner).GetUnoSlot(command);
        if(!slot) return {};
        std::unique_ptr<SfxPoolItem> state;
        css::uno::Any value;
        css::uno::Sequence<OUString> actions;
        if(owner->GetBindings().QueryState(slot->GetSlotId(),state)<SfxItemState::DEFAULT ||
           !state || !state->QueryValue(value) || !(value>>=actions) || !actions.hasElements())
            return {};
        // The upstream controller passes a signed 16-bit count.
        auto n=std::min<sal_Int32>(actions.getLength(),32767);
        query.names.assign(actions.getConstArray(),actions.getConstArray()+n);
        return frame;
    }
    if(query.kind==Kind::Depth || query.kind==Kind::Spacing) {
        auto fetch=[&](const OUString& command,css::uno::Any& result) {
            auto* slot=SfxSlotPool::GetSlotPool(owner).GetUnoSlot(command);
            if(!slot) return false;
            std::unique_ptr<SfxPoolItem> state;
            return owner->GetBindings().QueryState(slot->GetSlotId(),state)>=SfxItemState::DEFAULT &&
                   state && state->QueryValue(result);
        };
        if(query.kind==Kind::Depth) {
            if(!fetch(u".uno:ExtrusionDepth"_ustr,query.value) ||
               !fetch(u".uno:MetricUnit"_ustr,query.cap)) return {};
        } else if(!fetch(u".uno:FontworkCharacterSpacing"_ustr,query.value)) return {};
        return frame;
    }
    if(query.kind==Kind::Media) {
        // Fetch the selected object's values only during activation. Preserve
        // the provider's Any types and change only the requested mask bits.
        auto* slot=SfxSlotPool::GetSlotPool(owner).GetUnoSlot(u".uno:AVMediaToolBox"_ustr);
        if(!slot) return {};
        std::unique_ptr<SfxPoolItem> state;
        if(owner->GetBindings().QueryState(slot->GetSlotId(),state)<SfxItemState::DEFAULT ||
           !state || !state->QueryValue(query.value)) return {};
        css::uno::Sequence<css::uno::Any> fields;
        if(!(query.value>>=fields) || fields.getLength()!=10) return {};
        auto* values=fields.getArray();
        OUString url;
        if(!(values[0]>>=url) || url.isEmpty()) return {};
        if(query.selected.isEmpty()) {
            query.cap<<=url;
            return frame;
        }
        OUString previous;
        if(!(query.cap>>=previous) || previous!=url) return {};
        auto mask=AVMediaSetMask::NONE;
        const auto& action=query.selected;
        if(action==u"play" || action==u"pause" || action==u"stop") {
            mask=AVMediaSetMask::STATE;
            values[2]<<=sal_Int32(action==u"play" ? avmedia::MediaState::Play :
                                   action==u"pause" ? avmedia::MediaState::Pause : avmedia::MediaState::Stop);
            if(action==u"stop") {mask|=AVMediaSetMask::TIME;values[3]<<=0.0;}
        } else if(action==u"loop" || action==u"mute") {
            const int index=action==u"loop"?6:7;
            bool flag=false;
            if(!(values[index]>>=flag)) return {};
            values[index]<<=!flag;
            mask=index==6?AVMediaSetMask::LOOP:AVMediaSetMask::MUTE;
        } else if(action==u"back" || action==u"forward") {
            double time=0,duration=0;
            if(!(values[3]>>=time) || !(values[4]>>=duration) || !(duration>0)) return {};
            values[3]<<=std::clamp(time+(action==u"back"?-5.0:5.0),0.0,duration);
            mask=AVMediaSetMask::TIME|AVMediaSetMask::STATE;
        } else return {};
        values[1]<<=static_cast<sal_uInt32>(mask);
        query.value<<=fields;
        return frame;
    }
    if(query.kind==Kind::Classification) {
        const auto type=SfxClassificationHelper::getPolicyType();
        auto props=doc->getDocProperties();
        if(!props.is()) return {};
        sfx::ClassificationKeyCreator keys(type);
        if(sfx::getCreationOriginProperty(props->getUserDefinedProperties(),keys)
           ==sfx::ClassificationCreationOrigin::MANUAL) return {};
        SfxClassificationHelper policy(props);
        auto names=policy.GetBACNames();
        if(query.selected.isEmpty()) {
            if(names.empty()) return {};
            query.names=std::move(names);
        } else {
            if(std::find(names.begin(),names.end(),query.selected)==names.end()) return {};
        }
        query.value<<=SfxClassificationHelper::policyTypeToString(type);
        return frame;
    }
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

// Preserve the typed search arguments from tbunosearchcontrollers.cxx.
// The owning view is resolved at activation, including in multi-frame sessions.
static bool entryAction251(void* key,const char* command,const char* bytes,unsigned options) {
    using namespace css;
    auto* view=toolbarView251(key);
    if(!view || !bytes || !*bytes) return false;
    auto url=OUString::createFromAscii(command);
    OUString text=OStringToOUString(OString(bytes),osl_getThreadTextEncoding());
    if(url==u".uno:FindText" || url==u".uno:UpSearch" ||
       url==u".uno:DownSearch" || url==u".uno:FindAll") {
        auto frame=view->GetFrame().GetFrameInterface();
        if(!frame.is()) return false;
        auto flags=TransliterationFlags::NONE;
        if(!(options&1)) flags|=TransliterationFlags::IGNORE_CASE;
        if(!(options&2)) flags|=TransliterationFlags::IGNORE_DIACRITICS_CTL;
        if(SvtCTLOptions::IsCTLFontEnabled()) flags|=TransliterationFlags::IGNORE_KASHIDA_CTL;
        auto mode=url==u".uno:FindAll" ? SvxSearchCmd::FIND_ALL : SvxSearchCmd::FIND;
        auto args=comphelper::InitPropertySequence({
            {"SearchItem.SearchString",uno::Any(text)},
            {"SearchItem.CellType",uno::Any(sal_Int16(SvxSearchCellType::VALUE))},
            {"SearchItem.Backward",uno::Any(url==u".uno:UpSearch" || bool(options&8))},
            {"SearchItem.SearchFlags",uno::Any(sal_Int32(0))},
            {"SearchItem.TransliterateFlags",uno::Any(static_cast<sal_Int32>(flags))},
            {"SearchItem.Command",uno::Any(static_cast<sal_Int16>(mode))},
            {"SearchItem.AlgorithmType",uno::Any(sal_Int16(util::SearchAlgorithms_ABSOLUTE))},
            {"SearchItem.AlgorithmType2",uno::Any(sal_Int16(util::SearchAlgorithms2::ABSOLUTE))},
            {"SearchItem.SearchFormatted",uno::Any(bool(options&4))},
            {"UseAttrItemList",uno::Any(false)}
        });
        return comphelper::dispatchCommand(u".uno:ExecuteSearch"_ustr,frame,args);
    }
    sal_Int32 value=0;
    for(sal_Int32 i=0;i<text.getLength();++i) {
        if(text[i]<'0' || text[i]>'9') return false;
        const auto digit=text[i]-'0';
        if(value>(SAL_MAX_INT32-digit)/10) return false;
        value=value*10+digit;
    }
    if(!value && url!=u".uno:MailMergeExcludeEntry") return false;
    auto* dispatcher=view->GetDispatcher();
    const auto* slot=SfxSlotPool::GetSlotPool(view).GetUnoSlot(url);
    if(!slot || !dispatcher) return false;
    auto id=slot->GetSlotId();
    if(url==u".uno:MailMergeExcludeEntry") {
        // The checkbox slot supplies state only. Deliver its value through
        // Writer's synchronous current-entry handler without navigating.
        if(view!=SfxViewFrame::Current() || value>1) return false;
        auto* current=SfxSlotPool::GetSlotPool(view).GetUnoSlot(u".uno:MailMergeCurrentEntry"_ustr);
        if(!current) return false;
        SfxBoolItem exclude(id,value!=0);
        dispatcher->ExecuteList(current->GetSlotId(),SfxCallMode::SYNCHRON,{&exclude});
        return true;
    }
    if(url==u".uno:AbsoluteRecord") {
        SfxInt32Item position(TypedWhichId<SfxInt32Item>(FN_PARAM_1),value);
        dispatcher->ExecuteList(id,SfxCallMode::SYNCHRON,{&position});
        return true;
    }
    if(url==u".uno:MailMergeCurrentEntry") {
        // SwModule::ExecOther uses the active view. Do not queue a record
        // move that might run after a different document becomes active.
        if(view!=SfxViewFrame::Current()) return false;
        SfxInt32Item row(id,value);
        dispatcher->ExecuteList(id,SfxCallMode::SYNCHRON,{&row});
        return true;
    }
    if(url==u".uno:JumpToSpecificPage" && value<=65535) {
        SfxUInt16Item page(id,sal_uInt16(value));
        dispatcher->ExecuteList(id,SfxCallMode::ASYNCHRON,{&page});
        return true;
    }
    if(url==u".uno:ScalingFactor" && value>=10 && value<=400) {
        SvxZoomSliderItem scale(sal_uInt16(value),10,400,TypedWhichId<SvxZoomSliderItem>(id));
        dispatcher->ExecuteList(id,SfxCallMode::ASYNCHRON,{&scale});
        return true;
    }
    return false;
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
// Only live data fields keep a text snapshot. Repeated binding notices
// must not erase an edit or reset the caret while the user is typing.
class FieldSnapshot251 {
    void* gadget;
    FieldState251 paint;
    OString previous;
    int enabled=-1;
public:
    explicit FieldSnapshot251(const ToolState251& tool):gadget(tool.gadget),paint(tool.field) {}
    void publish(bool available,const OString& bytes) {
        if(available==enabled && bytes==previous) return;
        enabled=available;
        previous=bytes;
        paint(gadget,available,bytes.getStr());
    }
};
class FieldListener251 final : public SfxControllerItem {
    FieldSnapshot251 snapshot;
    bool total;
public:
    explicit FieldListener251(const ToolState251& tool)
        : snapshot(tool),total(std::string_view(tool.command)==".uno:RecTotal") {}
    void StateChangedAtToolBoxControl(sal_uInt16,SfxItemState state,const SfxPoolItem* item) override {
        OUString value;
        if(state>=SfxItemState::DEFAULT && item) {
            if(auto* count=dynamic_cast<const SfxStringItem*>(item))
                value=count->GetValue();
            else if(auto* position=dynamic_cast<const SfxInt32Item*>(item))
                value=OUString::number(position->GetValue());
            else if(auto* scale=dynamic_cast<const SvxZoomSliderItem*>(item))
                value=OUString::number(scale->GetValue());
        }
        bool available=state!=SfxItemState::DISABLED;
        if(total && value.isEmpty()) value=u"?"_ustr;
        snapshot.publish(available,OUStringToOString(value,osl_getThreadTextEncoding()));
    }
};
struct ToolGroup251 final : ToolbarSubscription251 {
    std::vector<std::unique_ptr<SfxControllerItem>> items;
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
        std::unique_ptr<SfxControllerItem> observer;
        if(tool.field) observer=std::make_unique<FieldListener251>(tool);
        else observer=std::make_unique<ToolListener251>(tool.gadget,paint);
        observer->Bind(slot->GetSlotId(),&bindings);
        observers->items.push_back(std::move(observer));
    }
    return observers;
}
