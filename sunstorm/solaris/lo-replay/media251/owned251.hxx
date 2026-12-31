// Private Motif Weld form model.
#include <osl/file.hxx>
#include <cstring>
#include "form251.h"
#include "scroll251.h"
#include <vcl/syschild.hxx>
#include <cmath>
#include <vcl/weld/Assistant.hxx>
#include <vcl/weld/Popover.hxx>
#include <vcl/weld/Menu.hxx>
#include <vcl/weld/MenuButton.hxx>
#include <vcl/weld/Toolbar.hxx>
#include <vcl/weld/Image.hxx>
#include <vcl/weld/DrawingArea.hxx>
#include <vcl/weld/LinkButton.hxx>
#include <com/sun/star/datatransfer/dnd/XDropTarget.hpp>
#include <vcl/virdev.hxx>
#include <vcl/windowstate.hxx>
#include <vcl/image.hxx>
#include <vcl/graph.hxx>
#include <vcl/event.hxx>
#include <vcl/BitmapReadAccess.hxx>
#include <vcl/BitmapWriteAccess.hxx>
#include <comphelper/processfactory.hxx>
#include <com/sun/star/system/SystemShellExecute.hpp>
#include <com/sun/star/system/SystemShellExecuteFlags.hpp>
#include <vcl/weld/TreeView.hxx>
#include <vcl/weld/TreeIter.hxx>
#include <vcl/weld/IconView.hxx>
#include <vcl/weld/EntryTreeView.hxx>
#include <vcl/weld/ComboBox.hxx>
#include <rtl/strbuf.hxx>
#include <vcl/weld/Notebook.hxx>
#include <vcl/weld/Expander.hxx>
#include <vcl/weld/ScrolledWindow.hxx>
#include <vcl/weld/Paned.hxx>
#include <tools/date.hxx>
#include <vcl/weld/Calendar.hxx>
#include <rtl/math.hxx>
#include <unotools/localedatawrapper.hxx>
#include <vcl/weld/SpinButton.hxx>
#include <vcl/weld/MetricSpinButton.hxx>
#include <vcl/weld/FormattedSpinButton.hxx>
#include <vcl/weld/EntryFormatter.hxx>
#include <vcl/help.hxx>
#include <vcl/weld/Spinner.hxx>
#include <vcl/weld/Scale.hxx>
#include <vcl/weld/Scrollbar.hxx>
#include <vcl/weld/TextView.hxx>
#include <vcl/weld/ToggleButton.hxx>
#include <vcl/weld/ProgressBar.hxx>
#include <vcl/weld/LevelBar.hxx>
#include <vcl/weld/RadioButton.hxx>
#include <vcl/weld/CheckButton.hxx>
#include <vcl/weld/Label.hxx>
#include <vcl/weld/Entry.hxx>
#include <vcl/weld/Box.hxx>
#include <vcl/weld/Grid.hxx>
#include <vcl/weld/Frame.hxx>
#include <vcl/inputctx.hxx>
#include <vcl/ptrstyle.hxx>
#include <X11/cursorfont.h>
#include <cppuhelper/implbase.hxx>
#include <com/sun/star/lang/DisposedException.hpp>
#include <com/sun/star/lang/SystemDependent.hpp>
#include <com/sun/star/awt/XWindow.hpp>
#include <com/sun/star/awt/XSystemDependentWindowPeer.hpp>
#include <com/sun/star/awt/SystemDependentXWindow.hpp>
#include <com/sun/star/awt/XWindowListener.hpp>
#include <com/sun/star/awt/XFocusListener.hpp>
#include <com/sun/star/awt/XKeyListener.hpp>
#include <com/sun/star/awt/XMouseListener.hpp>
#include <com/sun/star/awt/XMouseMotionListener.hpp>
#include <com/sun/star/awt/XPaintListener.hpp>
#include <comphelper/OAccessible.hxx>
#include <unotools/accessiblerelationsethelper.hxx>
#include <com/sun/star/accessibility/AccessibleRelationType.hpp>
#include <com/sun/star/accessibility/AccessibleRole.hpp>
#include <com/sun/star/accessibility/AccessibleStateType.hpp>
#include <com/sun/star/lang/IndexOutOfBoundsException.hpp>
#include <vcl/transfer.hxx>
#include <com/sun/star/datatransfer/dnd/XDragSource.hpp>
#include <com/sun/star/datatransfer/dnd/DragGestureEvent.hpp>
namespace weld {
namespace {
#include "canvas-owned251.hxx"
#include "snapshot-owned251.hxx"
#include "commands-owned251.hxx"
struct FormModel251;
#include "combo-state251.hxx"
#include "hierarchy251.hxx"
#include "selection251.hxx"
#include "columns251.hxx"
#include "style-owned251.hxx"
#include "local-window251.hxx"
// Widget callbacks capture only the owning Weld peer. Copy both words
// before dispatch so a callback can disconnect or replace itself.
template<typename... Args> struct PartSignal251 {
    void* peer=nullptr;
    void (*invoke)(void*,Args...)=nullptr;
    explicit operator bool() const {return peer!=nullptr;}
    void operator()(Args... args) const {invoke(peer,args...);}
    bool disconnect(void* owner) {
        if(peer!=owner) return false;
        *this={};
        return true;
    }
};
struct Part251 {
    Part251* earlierId=nullptr;
    rtl::Reference<comphelper::OAccessible> accessible251;
    std::unique_ptr<WindowSet251> windows;
    css::uno::Reference<css::awt::XWindow> component251(bool child) {
        if(!windows) windows=std::make_unique<WindowSet251>();
        if(!child) for(auto& p:windows->peers)
            if(!p->state.child && !p->state.disposed) return p.get();
        rtl::Reference<LocalWindow251> peer=new LocalWindow251(child);
        windows->peers.push_back(peer);
        peer->state.next=ops.local;ops.local=&peer->state;
        if(ops.handle && !operate(ATTACHLOCAL251)) {
            peer->dispose();
            throw css::uno::RuntimeException(u"Cannot attach Motif component window"_ustr);
        }
        return peer.get();
    }
    std::unique_ptr<Hierarchy251> tree;
    std::unique_ptr<Selection251> selection;
    std::unique_ptr<Columns251> columns;
    int eventRow=-1;
    selection251* syncSelection251() {
        if(!selection) return nullptr;
        selection->sync(tree.get());
        return &selection->wire;
    }
    std::unique_ptr<Style251> style;
    std::unique_ptr<ComboState251> combo;
    std::weak_ptr<FormModel251> content;
    widgetops251 ops{-1,0,-1,-1,0,0,0,0,0,0,DEFAULT_BG251,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr};
    css::uno::Reference<css::datatransfer::dnd::XDropTarget> dropTarget;
    std::unique_ptr<adjustment251[]> adjustments;
    std::unique_ptr<edit251> edit;
    int operate(int op,int* args=nullptr) const {return ops.handle && ops.op?ops.op(ops.handle,op,args):0;}
    OUString help,accessibleName,description,tip,buildable;
    bool hexpand=false,vexpand=false,rtl=false,listBound=false;
    void* cursorData=nullptr;
    int stripIcon=0;
    bool managedScroll=false;
    VclPolicyType policies[2]={VclPolicyType::AUTOMATIC,VclPolicyType::AUTOMATIC};
    PartSignal251<> notifyScroll;
    void* stripHandle=nullptr;
    PartSignal251<int,int,int,int,int> stripEvent;
    PartSignal251<> click;

    std::unique_ptr<Surface251> surface;
    OUString uri;
    std::shared_ptr<Commands251> commands;
    bool prepareImage251() {
        auto& image=*surface;
        ops.icon=nullptr;
        // An empty image is a valid placeholder and clears an earlier pixmap.
        if(image.name.isEmpty() && image.bitmap.IsEmpty()) return true;
        if(!image.prepare(layout)) return false;
        ops.icon=&image.callbacks;
        return true;
    }
    Part251* frameTitle=nullptr;
    OUString id, type, text, group;
    OString bytes;
    // Xt retains pointers into these records while the form is mounted.
    // Allocate only the appropriate record and keep its address stable.
    struct SpinState251 {
        double low=0,high=100,number=0,delta=1,jump=10;
        unsigned digits=0;
        bool wrapSpin=false;
    };
    mutable std::unique_ptr<SpinState251> spinData;
    mutable std::unique_ptr<calendar251> calendarData;
    mutable std::unique_ptr<range251> rangeData;
    SpinState251& spinState251() const {
        if(!spinData) spinData=std::make_unique<SpinState251>();
        return *spinData;
    }
    calendar251& calendarState251() const {
        if(!calendarData) calendarData=std::make_unique<calendar251>();
        return *calendarData;
    }
    range251& rangeState251() const {
        if(!rangeData) rangeData=std::make_unique<range251>(range251{0,100,0,1,10,0,0,0,0});
        return *rangeData;
    }
    bool ranged() const {return kind==RANGE251 || kind==SCROLL251;}
    bool validRange() const {
        const auto& range=rangeState251();
        auto span=sal_Int64(range.upper)-range.lower;
        return span>0 && span<=INT_MAX && range.step>0 && range.page>0 &&
               range.size>=0 && range.size<=span && range.value>=range.lower &&
               range.value<=range.upper-range.size && (kind!=SCROLL251 || range.size>0) &&
               (kind!=RANGE251 || range.step==1);
    }
    double step251(double value,double step,double minimum,double maximum) const {
        bool wrapSpin=spinState251().wrapSpin;
        if(wrapSpin && direction>0 && value>=maximum) return minimum;
        if(wrapSpin && direction<0 && value<=minimum) return maximum;
        return value+direction*step;
    }
    int direction=0;
    bool typing=false;
    // Keep the UI hierarchy even when layout flattens boxes for Xt.
    Part251* labeledBy=nullptr;
    int order=0,ordinal=0;
    bool detached=false;
    Part251* logicalParent=nullptr;
    Part251* parent=nullptr;
    layout251 layout{-1,0,0,0,0,0,0};
    std::vector<Part251*> pages;
    OUString tab;
    int requested=-1;
    std::vector<ComboBoxTextItem> options;
    int choice=-1;
    bool optionsChanged=false;
    void setDate(const Date& d) {
        auto first=d;first.SetDay(1);
        calendarState251()={d.GetYear(),d.GetMonth(),d.GetDay(),int(first.GetDayOfWeek()),d.GetDaysInMonth()};
    }
    Date date() const {const auto& cal=calendarState251();return Date(cal.day,cal.month,cal.year);}
    double percent=0;
    int kind=-1, response=-1, length=0;
    bool enabled=true, visible=true, active=false, select=false, mixed=false;
#include "masked251.inc"
    bool dirtyText=false,dirtyState=false,dirtySensitive=false,dirtyVisible=false;
};
struct PopupState251 {int cancelled=0;};
struct Peer251 {
    std::shared_ptr<PopupState251> popupLife;
    std::weak_ptr<PopupState251> life251() {
        if(!popupLife) popupLife=std::make_shared<PopupState251>();
        return popupLife;
    }
    virtual void openPopup251(unsigned long,int,int,std::function<void()>) {
        throw std::logic_error("Expected native popover");
    }
    virtual void closePopup251() {}
    virtual Part251* spin251(){return nullptr;}
    virtual void changed251(Part251&) {}
    virtual bool entryActivate251() {return false;}
    virtual void editEvent251(const celledit251&) {}
    virtual bool supported251() const {return true;}
    virtual bool detachPage251(FormModel251*,Part251*) {return false;}
    virtual Part251* part251() const=0;
    virtual ~Peer251()=default;
};
#include "size-group251.inc"
struct FormModel251 {
#include "size-model251.inc"
#include "order-model251.inc"
    VclPtr<vcl::Window> parent;
    OUString root,file,title,dialogId;
    window251 window{1,1,0,0,0,0,0,0,0,0,0,nullptr,nullptr,nullptr,nullptr,nullptr};
    std::deque<Part251> parts;
    VclPtr<SystemChildWindow> strip;
    int stripStart=0,stripEnd=0;
    Part251 *stripCanvas=nullptr,*stripView=nullptr;
    metric_scope251 measurements{};
    ~FormModel251(){
        strip.disposeAndClear();
        if(measurements.release) measurements.release(measurements.data);
    }
    Size measure251(const Part251& part,const OUString& text) {
        using Extent=int(*)(metric_scope251*,void*,int,const char*,const char*,int*,int*);
        static const auto extent=reinterpret_cast<Extent>(resolve251("sst251_text_extent_v1"));
        OString bytes;
        int width=0,height=0;
        const char* pattern=part.ops.style?part.ops.style->pattern:nullptr;
        if(!controlText251(part,text,bytes))
            fail251(file,part.id,"Motif text extent encoding");
        if(!extent ||
           !extent(&measurements,part.ops.handle,part.kind,pattern,bytes.getStr(),&width,&height))
            fail251(file,part.id,"Motif text extent");
        return Size(width,height);
    }
    std::vector<Peer251*> peers;

    std::vector<Part251*> rows;
    std::vector<item251> items;
    std::vector<layout251> layout;
    OString caption;
    int fields=0, def=-1, cancel=-1, defaultId=-1;
    bool running=false,popup=false,embedded=false,interimHost=false;
    Part251* wizard=nullptr;
    std::weak_ptr<FormModel251> pageOwner;
    Part251* pageHost=nullptr;
    bool panelsChanged=false;
    void releasePanel251() {
        auto outer=pageOwner.lock();
        if(!outer || !pageHost || pageHost->kind==PAGE251 || pageHost->type==u"WizardPage") return;
        // SetOptimalSize constructs the next panel before deleting the
        // preceding one. Never detach its replacement.
        if(pageHost->content.lock().get()==this) {
            pageHost->content.reset();
            outer->panelsChanged=true;
        }
    }

#include "message-model251.inc"
    int answerOverride=-1;
    // Hold just the active embedded models while Xt borrows their rows.
    // Each model has a separate namespace for controls and callbacks.
    struct MountedPage {
        std::shared_ptr<FormModel251> model;
        size_t first,limit;
    };
    std::vector<MountedPage> mounted;
    FormModel251& rowModel(size_t i) {
        for(auto& page:mounted)
            if(i>=page.first && i<page.limit) return *page.model;
        return *this;
    }
    bool mountPage(Part251& host) {
        auto child=host.content.lock();
        if(!child || child->pageHost!=&host) return false;
        for(auto* peer:child->peers) if(!peer->supported251()) return false;
        std::vector<Part251*> local;
        child->collect251(local,false);
        child->panelsChanged=false;
        mounted.push_back({child,rows.size(),rows.size()+local.size()});
        rows.insert(rows.end(),local.begin(),local.end());
        return true;
    }
    unsigned long popupWindow=0;
    int anchorX=0,anchorY=0;
    drop251 drop=nullptr;
    std::shared_ptr<void> owner;
    std::function<void(sal_Int32)> callback;
    static bool trace(){ return std::getenv("SST251_DIALOG_TRACE"); }
    // Only the parsed prefix is indexed. Runtime notebook pages can be
    // removed from the tail, so their addresses never enter these chains.
    Part251* idHeads[16]{};
    size_t parsedCount=0;
    void indexParsed251() {
        while(parsedCount<parts.size()) {
            auto& p=parts[parsedCount++];
            if(p.id.isEmpty()) continue;
            auto& head=idHeads[p.id.hashCode() & 15];
            p.earlierId=head;
            head=&p;
        }
    }
    Part251* find(const OUString& id) {
        if(id.isEmpty()) {
            for(auto& p:parts) if(p.id.isEmpty()) return &p;
            return nullptr;
        }
        Part251* first=nullptr;
        if(parsedCount) {
            for(auto* p=idHeads[id.hashCode() & 15];p;p=p->earlierId)
                if(p->id==id) first=p;
            if(first) return first;
        }
        for(size_t i=parsedCount;i<parts.size();++i)
            if(parts[i].id==id) return &parts[i];
        return nullptr;
    }
    void materialize251(Part251& part) {
        if(part.kind>=0 || part.id==dialogId) return;
        if(running) fail251(file,part.id,"late layout container");
        part.kind=GROUPBOX251;
        part.visible=true;
        for(auto& p:parts) {
            auto* node=p.logicalParent;
            while(node && node->kind<0) node=node->logicalParent;
            if(node==&part) p.parent=node;
        }
    }
    void activate(Part251& p,bool value,bool mixed=false) {
        if(p.mixed!=mixed) {p.mixed=mixed;p.dirtyText=true;}
        if(value && p.kind==RADIO251)
            for(auto& q:parts) if(q.kind==RADIO251 && q.group==p.group) {
                q.active=false; q.dirtyState=true;
            }
        p.active=value; p.dirtyState=true;
    }
    void indicator(Part251& p) {
        if(!running || !owner) return;
        using Update=void(*)(void*,int,int);
        static auto update=reinterpret_cast<Update>(indicatorHook251());
        auto it=std::find(rows.begin(),rows.end(),&p);
        if(update && it!=rows.end()) {
            int index=it-rows.begin();
            items[index].checked=p.kind==BUSY251?int(p.active):int(std::clamp(p.percent,0.0,100.0));
            update(this,index,items[index].checked);
        }
    }
    bool parse(MotifTree251& tree){
        if(tree.unsupported) return false;
        for(auto& menu:tree.menus) {
            parts.emplace_back();
            auto& p=parts.back();p.id=menu.id;p.type=menu.type;
            p.commands=std::make_shared<Commands251>();
            menu.partIndex=parts.size()-1;
            if(menu.parent) menu.parent->partIndex=menu.partIndex;
        }
        for(auto& item:tree.entries) {
                if(!item.parent || item.parent->partIndex>=parts.size()) return false;
                auto& p=parts[item.parent->partIndex];
                if(!p.commands->read(item)) return false;
                auto& row=p.commands->entries.back();
                if(item.partIndex!=SIZE_MAX) {
                    if(item.partIndex<=item.parent->partIndex || item.partIndex>=parts.size() || row.kind!=0)
                        return false;
                    row.sub=parts[item.partIndex].commands;
                }
                if(!row.bind251(item.props)) return false;
                if(auto it=item.props.find(u"image"_ustr);it!=item.props.end()) {
                    OUString name;
                    if(!tree.icon251(it->second,name)) return false;
                    row.setArt(name,{});
                }
        }
        indexParsed251();
        if(tree.nodes.empty()) return !tree.menus.empty();
        auto& top=tree.nodes.front();
        popup=top.type==u"GtkPopover";
        bool assistant=top.type==u"GtkAssistant";
        if(top.parent || (!embedded && !popup && !assistant && top.type!=u"GtkDialog" && top.type!=u"GtkMessageDialog")) return false;
        window.modal=property251(top.props,u"modal"_ustr)!=u"False";
        window.resizable=property251(top.props,u"resizable"_ustr)!=u"False";
        window.center=property251(top.props,u"window-position"_ustr)==u"center-on-parent";
        if(assistant) {
            if(tree.nodes.size()!=1) return false;
            wizard=&parts.emplace_back();wizard->id=top.id;wizard->type=top.type;
            title=property251(top.props,u"title"_ustr);dialogId=top.id;
            auto add=[&](int id,StandardButtonType type) {
                auto& p=parts.emplace_back();p.kind=ACTION251;p.response=id;
                p.id=u"wizard-action-"_ustr+OUString::number(id);p.type=u"GtkButton"_ustr;
                p.text=GetStandardText(type);
            };
            add(RET_HELP,StandardButtonType::Help);add(RET_NO,StandardButtonType::Back);
            add(RET_YES,StandardButtonType::Next);add(RET_OK,StandardButtonType::Finish);
            add(RET_CANCEL,StandardButtonType::Cancel);defaultId=RET_YES;
            return true;
        }
        if(interimHost && !tree.images.empty()) {
            stripStart=property251(top.props,u"margin-start"_ustr).toInt32();
            stripEnd=property251(top.props,u"margin-end"_ustr).toInt32();
        }
        title=property251(top.props,u"title"_ustr);dialogId=top.id;
        int actions=0;
        const auto helpRoot=file.copy(0,std::max<sal_Int32>(0,file.lastIndexOf('.')));
        for(auto& n:tree.nodes){
            if(trace()) std::fprintf(stderr,"owned251 parse %s %s\n",
                OUStringToOString(n.type,RTL_TEXTENCODING_UTF8).getStr(),
                OUStringToOString(n.id,RTL_TEXTENCODING_UTF8).getStr());
            // The UI tree is consumed once, including entries handled by
            // their parent which never acquire an independent part.
            auto* parentPart=n.parent && n.parent->partIndex<parts.size()
                ? &parts[n.parent->partIndex] : nullptr;
            if(n.parent && n.parent->type==u"GtkTreeView" && n.type==u"GtkTreeViewColumn") {
                auto* list=parentPart;
                if(!list) return false;
                if(!list->columns) list->columns=std::make_unique<Columns251>();
                n.partIndex=n.parent->partIndex;
                auto& cols=*list->columns;
                cols.headers=property251(n.parent->props,u"headers-visible"_ustr)!=u"False";
                auto& col=cols.at(cols.specs.size());
                col.title=property251(n.props,u"title"_ustr);
                col.visible=property251(n.props,u"visible"_ustr)!=u"False";
                col.width=std::max(0,int(property251(n.props,u"fixed-width"_ustr).toInt32()));
                continue;
            }
            // Renderers belong to the column currently being parsed.
            // The Weld controller populates the cells after construction.
            if(n.parent && n.parent->type==u"GtkTreeViewColumn") {
                if(!parentPart || !parentPart->columns || parentPart->columns->specs.empty())
                    return false;
                if(n.type==u"GtkCellRendererToggle") {
                    parentPart->columns->specs.back().radio |= property251(n.props,u"radio"_ustr)==u"True";
                    continue;
                }
                if(n.type==u"GtkCellRendererText" || n.type==u"GtkCellRendererPixbuf") continue;
                return false;
            }
            if(n.parent && n.parent->type==u"GtkTreeView" && n.type==u"GtkTreeSelection") {
                // WidgetBuilder adds visible=True to internal children, including
                // this nonvisual selection object. The tree owns the policy.
                if(!parentPart || parentPart->kind!=LIST251 || n.internal!="selection")
                    return false;
                for(const auto& [key,value]:n.props)
                    if(key!=u"visible" || value!=u"True") return false;
                continue;
            }
            if(n.parent && (n.parent->type==u"GtkComboBox" || n.parent->type==u"GtkComboBoxText")) {
                if(n.type==u"GtkCellRendererText" || n.type==u"GtkCellRendererPixbuf") continue;
                if(n.type==u"GtkEntry" && n.internal=="entry" && parentPart && parentPart->edit) {
                    auto& combo=*parentPart;
                    if(n.props.count(u"text"_ustr)) combo.text=property251(n.props,u"text"_ustr);
                    if(n.props.count(u"width-chars"_ustr))
                        combo.edit->columns=std::max(1,int(property251(n.props,u"width-chars"_ustr).toInt32()));
                    combo.edit->editable=property251(n.props,u"editable"_ustr)!=u"False";
                    continue;
                }
                return false;
            }
            if(n.parent && n.parent->type==u"GtkToolbar") {
                auto* bar=parentPart;
                if(!bar || !bar->commands || !bar->commands->read(n)) return false;
                if(n.type!=u"GtkToolItem") continue;
            }
            if(&n!=&top && !n.parent) return false;
            indexParsed251();
            if(!n.id.isEmpty() && find(n.id)) return false;
            n.partIndex=parts.size();
            auto& p=parts.emplace_back();
            p.id=n.id; p.type=n.type;
            if(n.parent) {
                p.logicalParent=p.parent=parentPart;
                if(!p.parent) return false;
                while(p.parent && p.parent->kind<0) p.parent=p.parent->parent;
            }
            if(&n==&top) {
                if(top.type==u"GtkMessageDialog" && !parseMessage(p,top,!tree.responses.empty())) return false;
                continue;
            }
            auto& props=n.props;
            p.help=helpRoot+"/"+p.id;
            p.layout.cell[0]=property251(n.packing,u"left-attach"_ustr).toInt32();
            p.layout.cell[1]=property251(n.packing,u"top-attach"_ustr).toInt32();
            p.layout.span[0]=std::max(1,int(property251(n.packing,u"width"_ustr).toInt32()));
            p.layout.span[1]=std::max(1,int(property251(n.packing,u"height"_ustr).toInt32()));
            p.tip=property251(props,u"tooltip-text"_ustr);
            p.accessibleName=property251(n.atk,u"AtkObject::accessible-name"_ustr);
            p.description=property251(n.atk,u"AtkObject::accessible-description"_ustr);
            p.layout.width=props.count(u"width-request"_ustr)?property251(props,u"width-request"_ustr).toInt32():-1;
            p.layout.height=props.count(u"height-request"_ustr)?property251(props,u"height-request"_ustr).toInt32():-1;
            if(props.count(u"can-focus"_ustr)) p.ops.canFocus=property251(props,u"can-focus"_ustr)==u"True";
            p.ops.focus=property251(props,u"has-focus"_ustr)==u"True";
            p.enabled=property251(props,u"sensitive"_ustr)!=u"False";
            p.visible=property251(props,u"visible"_ustr)==u"True";
            if(n.type==u"GtkToolItem") {
                if(!parentPart || parentPart->kind!=TOOLS251 || n.parent->type!=u"GtkToolbar") return false;
                // Command visibility and sensitivity control the container. Build its
                // contents even when hidden so a later show needs no new adapters.
                p.kind=TOOLHOST251;
                p.visible=p.enabled=true;
                auto& entries=parentPart->commands->entries;
                p.layout.value=std::count_if(entries.begin(),entries.end(),[](auto& e){return e.kind==4;});
                continue;
            }
            if(p.parent && (p.parent->kind==BOOK251 || p.parent->kind==SPLIT251)) {
                auto& container=*p.parent;
                if(n.type!=u"GtkBox" && n.type!=u"GtkGrid" && n.type!=u"GtkFrame") return false;
                if(container.kind==BOOK251) {
                    size_t i=container.pages.size();
                    if(i>=n.parent->tabs.size()) return false;
                    p.kind=PAGE251;p.tab=n.parent->tabs[i].first;p.text=n.parent->tabs[i].second;
                } else p.kind=PANE251;
                container.pages.push_back(&p);
                p.visible=true;
                continue;
            }
            if(n.type==u"GtkNotebook" || n.type==u"GtkPaned" || n.type==u"GtkScrolledWindow" || n.type==u"GtkExpander") {
                // A natural-size wrapper with both scrollbars forbidden has
                // no independent viewport. Keep its controls in the same row
                // as their siblings (e.g. the file chooser navigation bar).
                if(n.type==u"GtkScrolledWindow" && p.id.isEmpty() && p.visible && p.enabled
                   && p.layout.width<0 && p.layout.height<0
                   && property251(props,u"hscrollbar-policy"_ustr)==u"never"
                   && property251(props,u"vscrollbar-policy"_ustr)==u"never"
                   && property251(props,u"propagate-natural-width"_ustr)==u"True"
                   && property251(props,u"propagate-natural-height"_ustr)==u"True") {
                    if(parentPart && parentPart->type==u"GtkBox") materialize251(*parentPart);
                    continue;
                }
                p.kind=n.type==u"GtkNotebook"?BOOK251:n.type==u"GtkPaned"?SPLIT251:n.type==u"GtkScrolledWindow"?VIEW251:EXPAND251;
                p.layout.vertical=property251(props,u"orientation"_ustr)==u"vertical";
                p.layout.width=property251(props,u"width-request"_ustr).toInt32();
                p.layout.height=property251(props,u"height-request"_ustr).toInt32();
                if(p.kind==BOOK251) {
                    p.layout.count=n.tabs.size();p.layout.value=property251(props,u"page"_ustr).toInt32();
                    p.layout.hidden=property251(props,u"show-tabs"_ustr)==u"False";
                } else if(p.kind==SPLIT251) p.layout.value=property251(props,u"position"_ustr).toInt32();
                else if(p.kind==EXPAND251) {p.active=property251(props,u"expanded"_ustr)==u"True";p.text=property251(props,u"label"_ustr);}
                else {
                    const auto horizontal=property251(props,u"hscrollbar-policy"_ustr);
                    const auto vertical=property251(props,u"vscrollbar-policy"_ustr);
                    if(p.id.isEmpty() && horizontal==u"never" && vertical==u"never")
                        p.layout.value=VIEW_FIXED251;
                    else
                        p.layout.value=horizontal==u"always" || vertical==u"always" ? VIEW_STATIC251 : VIEW_AUTO251;
                }
                continue;
            }
            if(n.type==u"GtkStatusbar") {
                // The status text and colour swatch are separate Weld children.
                // Keep their own widgets inside a single native row.
                p.type=u"GtkBox"_ustr;
                p.kind=GROUPBOX251;
                p.layout.vertical=property251(props,u"orientation"_ustr)==u"vertical";
                p.visible=property251(props,u"visible"_ustr)!=u"False";
                p.ops.canFocus=0;
                continue;
            }
            if(n.type==u"GtkViewport" || n.type==u"GtkBox" || n.type==u"GtkGrid" || n.type==u"GtkButtonBox" || n.type==u"GtkFrame") {
                // Containers which are hidden or disabled need a real Xt
                // parent so their descendants inherit state as a unit.
                p.visible=property251(props,u"visible"_ustr)!=u"False";
                if(!p.enabled || !p.visible) p.kind=GROUPBOX251;
                p.layout.vertical=property251(props,u"orientation"_ustr)==u"vertical";
                if(n.type==u"GtkFrame") {
                    p.kind=GROUPBOX251;
                    p.layout.frame=1;
                    p.text=property251(props,u"label"_ustr);
                }
                if(n.type==u"GtkGrid") p.kind=GRID251;
                if(parentPart && parentPart->kind==PANE251 && n.type==u"GtkBox")
                    p.kind=GROUPBOX251;
                if(p.parent && p.parent->kind==GRID251 && n.type!=u"GtkGrid") p.kind=GROUPBOX251;
                if(n.type==u"GtkBox") for(const auto& g:tree.sizeGroups251())
                    if(std::find(g.m_aWidgets.begin(),g.m_aWidgets.end(),p.id)!=g.m_aWidgets.end()) {
                        p.kind=GROUPBOX251;
                        p.layout.vertical=property251(props,u"orientation"_ustr)==u"vertical";
                    }
                continue;
            }
            if(p.logicalParent && p.logicalParent->layout.frame==1 && n.role=="label") {
                if(n.type!=u"GtkLabel" || p.logicalParent->frameTitle) return false;
                p.logicalParent->frameTitle=&p;
                p.layout.frame=2;
            }
            if(n.type==u"GtkSeparator") {
                p.kind=SEPARATOR251;
                p.layout.vertical=property251(props,u"orientation"_ustr)==u"vertical";
                p.ops.canFocus=0;
                continue;
            }
            if(n.type==u"GtkLabel") p.kind=LABEL251;
            else if(n.type==u"GtkRadioButton") p.kind=RADIO251;
            else if(n.type==u"GtkCheckButton") p.kind=CHECK251;
            else if(n.type==u"GtkToggleButton" || n.type==u"GtkProgressBar" || n.type==u"GtkLevelBar") {
                if(!meter_toggleHook251() ||
                   (n.type!=u"GtkToggleButton" && props.count(u"image"_ustr)) || props.count(u"text"_ustr) ||
                   props.count(u"min-value"_ustr) || props.count(u"max-value"_ustr) ||
                   property251(props,u"orientation"_ustr)==u"vertical") return false;
                p.kind=n.type==u"GtkToggleButton"?TOGGLE251:METER251;
                if(p.kind==METER251) p.percent=100.0*property251(props,n.type==u"GtkLevelBar"?u"value"_ustr:u"fraction"_ustr).toDouble();
            }
            else if(n.type==u"GtkSpinButton") {
                if(!spinHook251()) return false;
                p.spinState251().wrapSpin=property251(props,u"wrap"_ustr)==u"True";
                if(property251(props,u"editable"_ustr)==u"False") {
                    p.edit=std::make_unique<edit251>();p.ops.edit=p.edit.get();
                    p.edit->editable=0;p.edit->columns=16;
                }
                p.kind=SPIN251;p.spinState251().digits=property251(props,u"digits"_ustr).toInt32();
                if(p.spinState251().digits>9) return false;
                if(auto* a=tree.adjustment251(property251(props,u"adjustment"_ustr))) {
                    auto read=[&](const OUString& key,double& v){
                        auto i=a->find(key); if(i!=a->end()) v=i->second.toDouble();
                        return std::isfinite(v) && std::abs(v)<=9e18/SpinButton::Power10(p.spinState251().digits);
                    };
                    if(!read(u"lower"_ustr,p.spinState251().low)||!read(u"upper"_ustr,p.spinState251().high)||!read(u"value"_ustr,p.spinState251().number)||
                       !read(u"step-increment"_ustr,p.spinState251().delta)||!read(u"page-increment"_ustr,p.spinState251().jump)||
                       p.spinState251().low>p.spinState251().high || p.spinState251().delta<=0) return false;
                } else if(!property251(props,u"adjustment"_ustr).isEmpty()) return false;
                p.spinState251().number=std::clamp(p.spinState251().number,p.spinState251().low,p.spinState251().high);
            }
            else if(n.type==u"GtkToolbar" || n.type==u"GtkMenuButton") {
                p.kind=n.type==u"GtkToolbar"?TOOLS251:MENU251;
                p.layout.vertical=property251(props,u"orientation"_ustr)==u"vertical";
                if(p.kind==MENU251 && !property251(props,u"popup"_ustr).isEmpty()) {
                    auto* menu=find(property251(props,u"popup"_ustr));
                    if(!menu || !menu->commands) return false;
                    p.commands=menu->commands;
                } else p.commands=std::make_shared<Commands251>();
            }
            else if(n.type==u"GtkImage" || n.type==u"GtkDrawingArea") {
                if(n.type==u"GtkDrawingArea" && (props.count(u"pixbuf"_ustr) || props.count(u"stock"_ustr))) return false;
                // Passive images belong to XmLabel. Only drawing areas need
                // the input, expose, pointer and XIM machinery of a canvas.
                p.kind=n.type==u"GtkImage"?LABEL251:CANVAS251;
                p.surface=std::make_unique<Surface251>();
                if(!tree.imageName251(props,p.surface->name)) return false;
                p.layout.width=property251(props,u"width-request"_ustr).toInt32();
                p.layout.height=property251(props,u"height-request"_ustr).toInt32();
            }
            else if(n.type==u"GtkLinkButton") {p.kind=LINK251;p.uri=property251(props,u"uri"_ustr);}
            else if(n.type==u"GtkTreeView" || n.type==u"GtkIconView") {
                if(n.parent && n.parent->type==u"GtkScrolledWindow") {
                    p.parent=parentPart->parent;
                    parentPart->kind=-1;
                }
                p.kind=LIST251;
            }
            else if(n.type==u"GtkComboBoxText" || n.type==u"GtkComboBox") {
                // BuilderBase consumes the GtkListStore schema. The controller
                // supplies rows via Weld, including icons and custom rendering.
                if(props.count(u"model"_ustr) && !n.items.empty()) return false;
                p.combo=std::make_unique<ComboState251>();
                p.kind=COMBO251;p.options=std::move(n.items);p.choice=n.active;
                if(props.count(u"active"_ustr)) p.choice=property251(props,u"active"_ustr).toInt32();
                if(property251(props,u"has-entry"_ustr)==u"True") {
                    p.edit=std::make_unique<edit251>();p.ops.edit=p.edit.get();
                    p.edit->editable=1;p.edit->columns=20;
                }
            }
            else if(n.type==u"GtkCalendar") {
                if(!calendarHook251()) return false;
                Date date(Date::SYSTEM);
                auto field=[&](const OUString& key,int current,int low,int high) {
                    auto it=props.find(key);
                    if(it==props.end()) return current;
                    int n=it->second.toInt32();
                    return n>=low && n<=high && OUString::number(n)==it->second ? n : -1;
                };
                // GTK month numbering starts at zero. Motif model dates start at one.
                int year=field(u"year"_ustr,date.GetYear(),1,9999);
                int month=field(u"month"_ustr,date.GetMonth()-1,0,11);
                int day=field(u"day"_ustr,date.GetDay(),1,31);
                if(year<0 || month<0 || day<0) return false;
                date=Date(day,month+1,year);
                if(day>date.GetDaysInMonth()) return false;
                p.kind=CALENDAR251;p.setDate(date);
            }
            else if(n.type==u"GtkSpinner") {
                if(!indicatorHook251()) return false;
                p.kind=BUSY251;
            }
            else if(n.type==u"GtkScale" || n.type==u"GtkScrollbar") {
                if(!rangeHook251()) return false;
                p.kind=n.type==u"GtkScale"?RANGE251:SCROLL251;
                p.rangeState251().vertical=property251(props,u"orientation"_ustr)==u"vertical";
                p.rangeState251().reverse=property251(props,u"inverted"_ustr)==u"True";
                if(auto* adj=tree.adjustment251(property251(props,u"adjustment"_ustr))) {
                    auto read=[&](const OUString& key,int& dest){
                        auto it=adj->find(key);
                        if(it==adj->end()) return true;
                        auto value=it->second.toDouble();
                        if(!(value>=INT_MIN && value<=INT_MAX) || value!=int(value)) return false;
                        dest=int(value); return true;
                    };
                    if(!read(u"lower"_ustr,p.rangeState251().lower) || !read(u"upper"_ustr,p.rangeState251().upper) ||
                       !read(u"value"_ustr,p.rangeState251().value) || !read(u"step-increment"_ustr,p.rangeState251().step) ||
                       !read(u"page-increment"_ustr,p.rangeState251().page) || !read(u"page-size"_ustr,p.rangeState251().size)) return false;
                } else if(!property251(props,u"adjustment"_ustr).isEmpty()) return false;
            }
            else if(n.type==u"GtkTextView") {
                if(!multilineHook251()) return false;
                if(props.count(u"buffer"_ustr)) {
                    auto* buffer=tree.buffer251(property251(props,u"buffer"_ustr));
                    if(!buffer) return false;
                    auto it=buffer->find(u"text"_ustr);
                    if(it!=buffer->end()) props.set(u"text"_ustr,it->second);
                }
                p.kind=MULTILINE251;
            }
            else if(n.type==u"GtkEntry") {
                // Non-secret keyboard hints do not restrict physical keyboard
                // or Compose input. The controller owns validation. PIN and
                // password still activate the mask below.
                const auto& purpose=property251(props,u"input-purpose"_ustr);
                if(!purpose.isEmpty() && purpose!=u"password" && purpose!=u"pin" &&
                   purpose!=u"digits" && purpose!=u"number" && purpose!=u"name" &&
                   purpose!=u"email" && purpose!=u"free-form") return false;
                if(props.count(u"placeholder-text"_ustr)) {
                    p.style=std::make_unique<Style251>();p.ops.style=&p.style->native;
                    if(!encode(property251(props,u"placeholder-text"_ustr),p.style->placeholder)) return false;
                    p.ops.style->hint=p.style->placeholder.getStr();
                }
                p.kind=FIELD251; p.length=property251(props,u"max-length"_ustr).toInt32();
                if(property251(props,u"editable"_ustr)==u"False") {
                    p.edit=std::make_unique<edit251>();
                    p.ops.edit=p.edit.get();p.edit->columns=36;p.edit->limit=p.length;
                }
            } else if(interimHost && n.type==u"GtkButton" && props.count(u"image"_ustr)
                      && !tree.responses.count(p.id) && n.parent==&top && (top.type==u"GtkBox" || top.type==u"GtkGrid")) {
                for(auto& im:tree.images) if(im.id==property251(props,u"image"_ustr)) {
                    const auto& name=property251(im.props,im.props.count(u"icon-name"_ustr)?u"icon-name"_ustr:u"icon_name"_ustr);
                    p.stripIcon=name==u"go-first"?1:name==u"media-skip-backward"?2:
                        name==u"media-skip-forward"?3:name==u"go-last"?4:name==u"document-new"?5:
                        name==u"pan-down-symbolic"?6:name==u"pan-up-symbolic"?7:0;
                    break;
                }
                if(!p.stripIcon || property251(top.props,u"orientation"_ustr)==u"vertical") return false;
                p.kind=PUSH251;
            } else if(n.type==u"GtkButton" && !tree.responses.count(p.id)){
                // SvtFileDialog defines only Help in action-widgets. The other
                // two buttons complete through connected click handlers.
                if(dialogId==u"ExplorerFileDialog" && n.parent->type==u"GtkButtonBox" &&
                   (p.id==u"open" || p.id==u"cancel")) {
                    p.kind=ACTION251;
                    p.response=p.id==u"open"?RET_OK:RET_CANCEL;
                    if(property251(props,u"has-default"_ustr)==u"True") defaultId=p.response;
                } else p.kind=PUSH251;
            } else if(n.type==u"GtkButton" && n.parent->type==u"GtkButtonBox"){
                auto it=tree.responses.find(p.id);
                if(it==tree.responses.end() || it->second<0) return false;
                p.kind=ACTION251; p.response=it->second; ++actions;
                if(property251(props,u"has-default"_ustr)==u"True") defaultId=p.response;
            } else return false;
            if(!p.stripIcon && props.count(u"image"_ustr) &&
               (p.kind==TOGGLE251 || p.kind==PUSH251 || p.kind==ACTION251 ||
                p.kind==MENU251 || p.kind==RADIO251 || p.kind==CHECK251)) {
                OUString name;
                if(!tree.icon251(property251(props,u"image"_ustr),name)) return false;
                if(!name.isEmpty()) {
                    p.surface=std::make_unique<Surface251>();
                    p.surface->name=name;
                }
            }
            p.mixed=property251(props,u"inconsistent"_ustr)==u"True";
            if(property251(props,u"use-markup"_ustr)==u"True" || (p.mixed && p.kind!=CHECK251) ||
               property251(props,u"use-stock"_ustr)==u"True") return false;
            if((p.kind==FIELD251 || p.kind==SPIN251) && (property251(props,u"visibility"_ustr)==u"False" ||
                property251(props,u"input-purpose"_ustr)==u"password" || property251(props,u"input-purpose"_ustr)==u"pin")) p.mask251(true);
            if((p.kind==FIELD251 || p.kind==SPIN251 || p.kind==MULTILINE251) &&
               (props.count(u"xalign"_ustr) || props.count(u"justification"_ustr) || props.count(u"width-chars"_ustr))) {
                if(!p.edit) {
                    p.edit=std::make_unique<edit251>();p.ops.edit=p.edit.get();
                    p.edit->columns=p.kind==SPIN251?16:36;p.edit->limit=p.length;
                    p.edit->editable=property251(props,u"editable"_ustr)!=u"False";
                }
                auto columns=property251(props,u"width-chars"_ustr).toInt32();
                if(columns>0) p.edit->columns=std::min<int>(columns,32767);
                double x=property251(props,u"xalign"_ustr).toDouble();
                auto& justify=property251(props,u"justification"_ustr);
                p.edit->align=justify==u"right" || x>=0.75?2:justify==u"center" || x>=0.25?1:0;
            }
            p.text=(p.kind==FIELD251 || p.kind==MULTILINE251)?property251(props,u"text"_ustr):BuilderUtils::convertMnemonicMarkup(property251(props,u"label"_ustr));
            if(p.kind==COMBO251 && p.edit && p.choice>=0 && p.choice<int(p.options.size()))
                p.text=p.options[p.choice].m_sItem;
            if(p.kind==SPIN251) p.text=Application::GetSettings().GetLocaleDataWrapper().getNum(
                std::llround(p.spinState251().number*SpinButton::Power10(p.spinState251().digits)),p.spinState251().digits,false,true);
            p.active=p.mixed?false:p.kind==MULTILINE251?property251(props,u"editable"_ustr)==u"False":property251(props,u"active"_ustr)==u"True";
            if(p.kind==RADIO251) {
                auto it=tree.groups.find(p.id);
                p.group=it==tree.groups.end()?p.id:it->second;
            }
        }
        indexParsed251();
        if(interimHost && top.type==u"GtkGrid") {
            for(auto& p:parts) if(p.type==u"GtkDrawingArea") {
                auto* view=p.logicalParent;
                while(view && view->kind!=VIEW251) view=view->logicalParent;
                if(view && view->logicalParent && view->logicalParent->layout.cell[0]==0) {
                    if(stripCanvas) return false;
                    stripCanvas=&p;stripView=view;
                }
            }
        }
        for(auto& p:parts) {
            if(p.kind==BOOK251 && p.layout.count!=int(p.pages.size())) return false;
            if(p.kind==SPLIT251 && p.pages.size()!=2) return false;
        }
        for(auto& p:parts) if(p.kind==RADIO251) {
            auto* group=find(p.group);
            if(!group || group->kind!=RADIO251 || group->group!=group->id) return false;
        }
        for(const auto& pair:tree.mnemonics) {
            auto* label=find(pair.first);auto* target=find(pair.second);
            if(!label || label->kind!=LABEL251 || !target) continue;
            if(!label->style) label->style=std::make_unique<Style251>();
            label->ops.style=&label->style->native;
            label->ops.style->mnemonic=&target->ops;
            target->labeledBy=label;
        }
        if(!readSizes(tree)) return false;
        return (embedded || popup)?actions==0:(message || actions) && size_t(actions)==tree.responses.size();
    }
    static bool encode(const OUString& text,OString& out){
        auto enc=osl_getThreadTextEncoding();
        out=OUStringToOString(text,enc);
        return out.indexOf(char(0))<0 && OStringToOUString(out,enc)==text;
    }
    static bool controlText251(const Part251& p,const OUString& text,OString& bytes) {
        // Numeric unit suffixes use typographic primes in Writer. Keep
        // character offsets identical in the single-byte Motif editor
        // and measure the same characters that XmTextField will draw.
        if(p.kind==SPIN251 && !p.mask)
            return encode(text.replace(0x2033, u'"').replace(0x2032, u'\'')
                              .replace(0x00a0, u' ').replace(0x202f, u' '),bytes);
        // A choice label is display-only. Keep the original option, index
        // and ID for filter lookup, and never rewrite editable paths.
        if(p.kind==COMBO251 && !p.edit && text.indexOf(u'\u2013')>=0)
            return encode(text,bytes) || encode(text.replace(0x2013,u'-'),bytes);
        return encode(text,bytes);
    }
    static bool displayText251(const Part251& p,const OUString& text,OString& bytes) {
        if(p.kind==CHECK251 && p.mixed) return encode(u"[-] "_ustr+text,bytes);
        if(!p.mask) return controlText251(p,text,bytes);
        bytes=OString(std::string(text.getLength(),'*').c_str());
        return true;
    }
#include "combo-pack251.inc"
    static bool packOptions(Part251& p,item251& item){
        if(p.kind==COMBO251) return packCombo251(p,item);
        if(p.selection) p.selection->wire.dirty=1;
        if(p.columns) p.columns->prepare(p.layout);
        OStringBuffer rows;
        if(p.tree && p.tree->decorated) {
            p.ops.artOwner=&p;
            p.ops.art=[](void* data,int row,int col,int size,rowstyle251* style)->canvas251* {
                auto& part=*static_cast<Part251*>(data);
                auto& h=*part.tree;
                if(size_t(row)>=h.visible.size() || h.visible[row]>=h.size()) return nullptr;
                auto& d=h.nodes[h.visible[row]].decor;
                if(d) {style->rgb=d->rgb;style->bold=d->emphasis(col);}
                try {
                    if(part.columns && col<int(part.columns->specs.size()) && part.columns->specs[col].render) {
                        auto draw=part.columns->specs[col].render;
                        OUString id=part.options[h.visible[row]].m_sId;
                        auto bitmap=draw(id,style->width,style->height,style->selected);
                        if(bitmap.IsEmpty()) return nullptr;
                        if(!h.scratch) h.scratch=std::make_unique<Surface251>();
                        auto& s=*h.scratch;
                        s.bitmap=std::move(bitmap);s.fit=false;
                        style->custom=1;
                        return s.prepare(layout251{})?&s.callbacks:nullptr;
                    }
                    if(!d) return nullptr;
                    for(auto& a:d->images) if(a.column==col) {
                        if(!h.scratch) h.scratch=std::make_unique<Surface251>();
                        auto& s=*h.scratch;
                        s.bitmap=a.name.isEmpty()?a.image : ::Image(StockImage::Yes,a.name).GetBitmap();
                        if(s.bitmap.IsEmpty()) return nullptr;
                        s.fit=true;
                        layout251 box{};box.width=box.height=size;
                        return s.prepare(box)?&s.callbacks:nullptr;
                    }
                } catch(...) {return nullptr;}
                return nullptr;
            };
            p.ops.tip=[](void* data,int row)->const char* {
                auto& h=*static_cast<Part251*>(data)->tree;
                if(size_t(row)>=h.visible.size() || h.visible[row]>=h.size()) return nullptr;
                auto& d=h.nodes[h.visible[row]].decor;
                if(!d) return nullptr;
                try {
                    auto& label=d->tip.isEmpty()?d->accessible:d->tip;
                    return !label.isEmpty() && encode(label,h.tooltip)?h.tooltip.getStr():nullptr;
                } catch(...) {return nullptr;}
            };
        }
        if(p.tree) {p.tree->rebuild();p.tree->hits.resize(p.tree->visible.size());}
        int count=p.tree?int(p.tree->visible.size()):int(p.options.size());
        for(int j=0;j<count;++j) {
            int i=p.tree?p.tree->visible[j]:j;
            OString bytes;
            if(!encode(p.options[i].m_sItem,bytes)) return false;
            if(p.tree) {
                const auto& node=p.tree->nodes[i];
                for(int n=0;n<node.depth+node.indent;++n) rows.append("  ");
                auto& hit=p.tree->hits[j];
                hit.indent=2*(node.depth+node.indent);
                hit.branch=p.tree->expanders && p.tree->branch(i);
                hit.disabled=node.disabled;
                hit.toggle=!node.separator && (p.tree->toggle || node.toggle);
                if(hit.branch) rows.append(node.open?"[-] ":"[+] ");
                if(hit.toggle) {
                    if(p.tree->radio) rows.append(node.state==TRISTATE_TRUE?"(*) ":"( ) ");
                    else rows.append(node.state==TRISTATE_TRUE?"[x] ":node.state==TRISTATE_INDET?"[-] ":"[ ] ");
                }
                if(node.separator) rows.append("----------------");
                else if(node.decor && node.decor->hasImage(0) &&
                    (!p.layout.ncols || p.layout.columns[0].visible)) rows.append("      ");
            }
            if(p.layout.ncols) {
                rows.append(char(0)); // end expander and toggle prefix
                for(int col=0;col<p.layout.ncols;++col) {
                    const auto* cells=p.tree?p.tree->nodes[i].cells.get():nullptr;
                    auto* cell=cells && col<int(cells->size())?&(*cells)[col]:nullptr;
                    bool toggle=cell && cell->toggle && !p.tree->nodes[i].separator;
                    int align=cell && cell->align>=0?cell->align+1:0;
                    rows.append(char(align | (toggle?16:0)));
                    if(toggle) {
                        if(p.layout.columns[col].visible) p.tree->hits[j].toggle|=2;
                        if(p.columns->specs[col].radio)
                            rows.append(cell->state==TRISTATE_TRUE?"(*) ":"( ) ");
                        else rows.append(cell->state==TRISTATE_TRUE?"[x] ":cell->state==TRISTATE_INDET?"[-] ":"[ ] ");
                    }
                    if(col && p.tree && p.tree->nodes[i].decor && p.tree->nodes[i].decor->hasImage(col))
                        rows.append("      ");
                    if(!col) rows.append(bytes);
                    else if(cell) {
                        OString text;
                        if(!encode(cell->text,text)) return false;
                        rows.append(text);
                    }
                    rows.append(char(0));
                }
            } else {rows.append(bytes);rows.append(char(0));}
        }
        p.bytes=rows.makeStringAndClear();
        if(p.tree) {
            const char* text=p.bytes.getStr();
            for(auto& hit:p.tree->hits) {
                hit.row=text;text+=std::strlen(text)+1;
                for(int col=0;col<p.layout.ncols;++col) text+=2+std::strlen(text+1);
            }
            p.layout.hits=p.tree->hits.data();
        }
        item={p.kind,p.enabled,p.tree?p.tree->screen(p.choice):p.choice,count,p.bytes.getStr(),1};
        p.optionsChanged=false;
        return true;
    }
    bool reject251(const char* stage,const Part251* p=nullptr) const {
        // Identify failed contracts without logging field contents or filenames.
        std::fprintf(stderr,"weld251 prepare %s widget=%s stage=%s rows=%zu default=%d cancel=%d\n",
            OUStringToOString(file,RTL_TEXTENCODING_UTF8).getStr(),
            OUStringToOString(p?p->id:dialogId,RTL_TEXTENCODING_UTF8).getStr(),
            stage,rows.size(),def,cancel);
        return false;
    }
    bool prepare(){
        if(running || Application::GetDialogCancelMode()!=DialogCancelMode::Off ||
           !encode(title,caption)) return reject251("dialog state or caption encoding");
        for(auto* peer:peers) if(!peer->supported251()) return reject251("event handlers",peer->part251());
        rows.clear(); items.clear(); def=cancel=-1;
        collect251(rows,false);
        mounted.clear();
        panelsChanged=false;
        if(wizard) {
            int index=wizard->layout.value;
            if(index<0 || index>=int(wizard->pages.size())) return reject251("wizard page",wizard);
            auto& page=*wizard->pages[index];
            if(!mountPage(page)) return reject251("wizard mount",&page);
            if(!page.text.isEmpty() && !encode(title+u" - "_ustr+page.text,caption)) return reject251("wizard title",&page);
        }
        // Appending an active page can introduce another notebook.
        for(size_t i=0;i<rows.size();++i) {
            auto& page=*rows[i];
            if(page.content.expired()) continue;
            if(page.kind!=PAGE251) {
                if((page.kind!=GROUPBOX251 && page.kind!=GRID251) || !mountPage(page)) return reject251("container mount",&page);
                continue;
            }
            auto* book=page.parent;
            if(!book || book->kind!=BOOK251) return reject251("notebook parent",&page);
            int current=book->layout.value;
            if(current>=0 && size_t(current)<book->pages.size() &&
               book->pages[current]==&page && !mountPage(page)) return reject251("notebook mount",&page);
        }
        fields=rows.size();
        std::vector<Part251*> buttons;
        collect251(buttons,true);
        for(auto* button:buttons) {
            auto& p=*button;
            if(dialogId==u"ExplorerFileDialog" && (p.id==u"open" || p.id==u"cancel") && !p.click)
                return reject251("file action handler",&p);
            if(p.enabled && p.response==defaultId) def=rows.size();
            if(p.enabled && (p.response==RET_CANCEL || p.response==RET_CLOSE)) cancel=rows.size();
            rows.push_back(&p);
        }
        if(message) {
            if(cancel<0 && rows.size()==size_t(fields+1) && rows[fields]->enabled && rows[fields]->response==RET_OK)
                cancel=fields;
            if(cancel<0 && rows.size()==size_t(fields+2)) {
                auto* a=rows[fields];auto* b=rows[fields+1];
                if(a->enabled && b->enabled && ((a->response==RET_YES && b->response==RET_NO) ||
                   (b->response==RET_YES && a->response==RET_NO))) cancel=a->response==RET_NO?fields:fields+1;
            }
            if(def<0 && defaultId<0) def=cancel;
        }
        if(wizard && def<0) for(int i=fields;i<int(rows.size());++i)
            if(rows[i]->enabled && rows[i]->response==RET_OK) def=i;
        if((!popup && (cancel<0 || def<0)) || rows.empty() || rows.size()>size_t(std::numeric_limits<int>::max())) return reject251("action roles or row count");
        layout.clear();
        for(auto* row:rows) row->layout.sizeGroup[0]=row->layout.sizeGroup[1]=0;
        assignSizes(sizeSets);
        for(auto& page:mounted) assignSizes(page.model->sizeSets);
        for(auto* p:rows) {
            auto& model=rowModel(layout.size());
            auto* parentRow=p->parent;
            if(!parentRow && model.pageHost && model.pageHost->type!=u"WizardPage")
                parentRow=model.pageHost;
            if(parentRow && p->kind!=ACTION251) {
                auto it=std::find(rows.begin(),rows.end(),parentRow);
                if(it==rows.end() || size_t(it-rows.begin())>=layout.size()) return reject251("parent ordering",p);
                p->layout.parent=it-rows.begin();
                // Resolve the flattened child list for this mount only.
                // A second child rules out a full-area attachment.
                if(parentRow->kind==VIEW251 && parentRow->layout.value==VIEW_FIXED251) {
                    auto& policy=layout[p->layout.parent].value;
                    policy=policy==VIEW_FIXED251 && p->kind==CANVAS251
                        ? VIEW_FILL_CANVAS251 : VIEW_AUTO251;
                }
            }
            if(p->kind==BOOK251 && p->pages.empty()) p->layout.value=-1;
            else if(p->kind==BOOK251 && (p->layout.value<0 || p->layout.value>=int(p->pages.size()))) return reject251("notebook selection",p);
            if(p->kind==BOOK251 || p->kind==SPLIT251) {
                p->layout.count=p->pages.size();
                int i=0;
                for(auto* page:p->pages) {
                    page->layout.value=p->kind==BOOK251?i:(i==0?p->layout.value:0);
                    page->layout.hidden=p->layout.hidden;
                    page->layout.vertical=p->layout.vertical;
                    ++i;
                }
            }
            if(p->commands) {
                if(!p->commands->pack()) return reject251("commands",p);
                p->layout.commands=p->commands->wire.data();
                p->length=p->commands->wire.size();
            }
            p->ops.width=p->layout.width;p->ops.height=p->layout.height;
            if(p->layout.frame==1 && p->frameTitle) p->layout.frame=3;
            p->layout.ops=&p->ops;
            layout.push_back(p->layout);
            if(p->kind==CANVAS251) {
                if(!p->surface->draw || !p->surface->prepare(p->layout)) return reject251("drawing area",p);
                items.push_back({p->kind,p->enabled,0,0,reinterpret_cast<const char*>(&p->surface->callbacks),0});
                continue;
            }
            if(p->type==u"GtkImage") {
                if(!p->prepareImage251()) return reject251("image",p);
            } else if(p->surface && !p->ops.icon) {
                if(!p->surface->prepare(layout251{})) return reject251("icon",p);
                p->ops.icon=&p->surface->callbacks;
            }
            if(p->kind==LINK251 && !p->select) return reject251("link",p);
            if(p->kind==COMBO251 || p->kind==LIST251) {
                items.emplace_back();
                if(!packOptions(*p,items.back())) return reject251("options",p);
                layout.back().columns=p->layout.columns;layout.back().ncols=p->layout.ncols;
                layout.back().hits=p->layout.hits;
                layout.back().selection=p->syncSelection251();
                continue;
            }
            if(p->kind==CALENDAR251) {
                items.push_back({p->kind,p->enabled,0,0,reinterpret_cast<const char*>(&p->calendarState251()),0});
                continue;
            }
            auto& localPeers=model.peers;
            if(p->kind==SPIN251 && std::count_if(localPeers.begin(),localPeers.end(),[p](Peer251* w){return w->spin251()==p;})!=1) return reject251("spin adapter",p);
            if(p->ranged()) {
                if(!p->validRange()) return reject251("range",p);
                items.push_back({p->kind,p->enabled,0,0,reinterpret_cast<const char*>(&p->rangeState251()),0});
                continue;
            }
            if(!displayText251(*p,p->text,p->bytes) || (p->kind==ACTION251 && p->text.isEmpty() && !p->ops.icon)) return reject251("display text or action",p);
            int state=p->kind==METER251?int(std::clamp(p->percent,0.0,100.0)):p->mixed?2:int(p->active);
            items.push_back({p->kind,p->enabled,state,p->length,p->bytes.getStr(),p->select});
        }
        if(!popup && !embedded) {
            auto* top=find(dialogId);
            if(!top || layout.empty()) return reject251("window");
            window.ops=&top->ops;
            layout.front().window=&window;
        }
        if(popup) {
            layout.push_back({-1,0,0,0,0,anchorX,anchorY,nullptr});
            if(auto* top=find(dialogId)) layout.back().ops=&top->ops;
        }
        return true;
    }
    static int change(void* ptr,int index,const char* value,int active) noexcept {
        try {return changeImpl(ptr,index,value,active);}
        catch(...) {std::fprintf(stderr,"weld251 failed native change callback\n");return 0;}
    }
    static int changeImpl(void* ptr,int index,const char* value,int active){
        auto& s=*static_cast<FormModel251*>(ptr);
        if(index<0 || index>=s.fields) return 0;
        auto& p=*s.rows[index];
        auto& origin=s.rowModel(index);
        const int oldPage=p.kind==BOOK251?p.layout.value:-1;
        auto* editEvent=p.kind==LIST251 && active==-3?reinterpret_cast<const celledit251*>(value):nullptr;
        const bool activation=(p.kind==FIELD251 || (p.kind==COMBO251 && p.edit)) &&
                              !value && active==ENTRY_ACTIVATE251;
        bool handled=false;
        if(editEvent || activation) { /* dispatched to the owning peer below */ }
        else if(p.kind==TOOLS251 || p.kind==MENU251) {
            if(!p.commands->choose(active)) return 1;
        }
        else if(p.kind==LINK251 || p.kind==PUSH251) { /* handler below */ }
        else if(p.kind==LIST251 && value && *value=='H') {
            if(!p.columns || active<0 || active>=p.layout.ncols) return 0;
            p.columns->clicked=active;
        }
        else if(p.kind==LIST251) {
            if(p.tree) {
                if(active<0 || active>=int(p.tree->visible.size())) return 1;
                if(value && *value=='T') {
                    int col=reinterpret_cast<const celltoggle251*>(value)->column;
                    if(col<0 || col>=p.layout.ncols) return 0;
                    p.tree->action=3;
                    p.tree->focusToggle=col;
                } else {
                    p.tree->action=value?value[0]-48:0;
                    p.tree->focusToggle=-1;
                }
                active=p.tree->visible[active];
                if(active>=p.tree->size() || p.tree->nodes[active].disabled) return 1;
            }
            if(active<0 || active>=int(p.options.size())) return 1;
            p.active=value!=nullptr;
            if(p.tree && p.tree->clicks==1) p.active=true;
            p.eventRow=active;
            if(p.selection) {
                if(!value) p.selection->receive(p.tree.get());
                p.choice=p.selection->first();
            } else {
                if(p.choice==active && !p.active) return 1;
                p.choice=active;
            }
        }
        else if(p.kind==COMBO251 && value && p.edit) {
            p.typing=true;
            auto text=OStringToOUString(OString(value),osl_getThreadTextEncoding());
            auto& c=*p.combo;
            bool complete=c.completion && text.getLength()>p.text.getLength();
            p.text=text;p.choice=-1;p.edit->positioned=0;
            for(int i=0;i<int(p.options.size());++i) {
                const auto& option=p.options[i].m_sItem;
                if(text==option) {p.choice=i;break;}
                if(complete && (c.matchCase?option.startsWith(text):option.startsWithIgnoreAsciiCase(text))) {
                    p.text=option;p.choice=i;p.edit->anchor=text.getLength();
                    p.edit->cursor=option.getLength();p.edit->positioned=1;
                    break;
                }
            }
            if(!encode(p.text,c.current)) return 0;
            c.wire.entry=c.current.getStr();
        }
        else if(p.kind==COMBO251) {
            p.typing=false;
            if(p.edit) p.edit->positioned=0;
            if(active<0 || active>=int(p.options.size())) return 1;
            p.choice=active;p.dirtyState=true;p.optionsChanged=true;
            p.text=p.options[active].m_sItem;
            p.combo->remember(p.text);
        }
        else if(p.kind==BOOK251) {
            if(active<0 || active>=int(p.pages.size())) return 0;
            p.requested=active;
        }
        else if(p.kind==EXPAND251) {p.active=active;p.dirtyState=true;}
        else if(p.kind==CALENDAR251) {
            Date d=p.date();
            if(active==43 || active==44) {
                if((active==43 && p.calendarState251().year==1 && p.calendarState251().month==1) ||
                   (active==44 && p.calendarState251().year==9999 && p.calendarState251().month==12)) return 1;
                d.SetDay(1);d.AddMonths(active==43?-1:1);
                d.SetDay(std::min(p.calendarState251().day,int(d.GetDaysInMonth())));
            } else {
                int day=active%100-p.calendarState251().offset;
                if(day<1 || day>p.calendarState251().count) return 1;
                d.SetDay(day);
            }
            p.setDate(d);p.active=active>100;p.dirtyState=true;
        }
        else if(p.mask && value && (p.kind==FIELD251 || p.kind==SPIN251)) {
            if(!p.acceptMask251(value)) return 0;
            p.dirtyText=true;
            if(p.kind==SPIN251) {p.typing=true;p.direction=active;}
        }
        else if(p.kind==SPIN251) {
            p.typing=value!=nullptr;p.direction=active;
            if(value) p.text=OStringToOUString(OString(value),osl_getThreadTextEncoding());
            p.dirtyText=true;
        }
        else if(p.ranged()) {
            p.rangeState251().value=active;
            p.rangeState251().reason=value && *value?*value-'0':0;
        }
        else if((p.kind==FIELD251 || p.kind==MULTILINE251) && value) {
            p.text=OStringToOUString(OString(value),osl_getThreadTextEncoding());
            p.dirtyText=true;
        } else if(p.kind==TOGGLE251 || p.kind==CHECK251 || p.kind==RADIO251)
            origin.activate(p,p.kind==RADIO251 || active);
        else return 0;
        auto keep=s.owner;
        auto& current=origin.peers;
        if(p.kind==PUSH251 && p.click) {
            auto click=p.click;
            click();
            if(!s.running) return -1;
        }
        auto peers=current;
        for(auto* peer:peers) {
            if(std::find(current.begin(),current.end(),peer)!=current.end()) {
                if(activation) {
                    if(!handled && peer->part251()==&p) handled=peer->entryActivate251();
                } else if(!editEvent) peer->changed251(p);
                else if(peer->part251()==&p) peer->editEvent251(*editEvent);
            }
            if(!s.running) return -1;
        }
        if(p.ranged()) p.rangeState251().reason=0;
        // Retain the old rows until Xt returns from the current callback.
        if(s.panelsChanged || std::any_of(s.mounted.begin(),s.mounted.end(),
            [](const MountedPage& page){return page.model->panelsChanged;})) return REMOUNT251;
        if(p.kind==BOOK251) {
            if(p.requested>=0) {p.layout.value=p.requested;p.requested=-1;}
            // Do not destroy a widget from inside its own Xt callback.
            if(oldPage!=p.layout.value && std::any_of(p.pages.begin(),p.pages.end(),
                [](Part251* page){return !page->content.expired();})) return REMOUNT251;
        }
        for(size_t i=0;i<s.rows.size();i++) {
            auto& row=*s.rows[i];
            s.items[i].enabled=row.enabled;
            if(row.commands) {
                if(!row.commands->pack()) return 0;
                row.layout.commands=row.commands->wire.data();
                s.items[i].length=row.commands->wire.size();
            }
            auto* windowState=s.layout[i].window;
            s.layout[i]=row.layout;
            s.layout[i].window=windowState;
            if(row.kind==COMBO251 || row.kind==LIST251) {
                s.items[i].checked=row.tree?row.tree->screen(row.choice):row.choice;
                if(row.optionsChanged && !packOptions(row,s.items[i])) return 0;
                s.layout[i].columns=row.layout.columns;s.layout[i].ncols=row.layout.ncols;
                s.layout[i].hits=row.layout.hits;
                s.layout[i].selection=row.syncSelection251();
                continue;
            }
            if(row.ranged()) {if(!row.validRange()) return 0; continue;}
            s.items[i].checked=row.kind==METER251?int(std::clamp(row.percent,0.0,100.0)):row.mixed?2:int(row.active);
            if(row.dirtyText && row.kind!=MULTILINE251) {
                if(!displayText251(row,row.text,row.bytes)) return 0;
                s.items[i].text=row.bytes.getStr();
            }
        }
        return activation && !handled?ENTRY_DEFAULT251:1;
    }
    unsigned long handle(){
        auto* data=parent?parent->GetSystemData():nullptr;
        return data?data->GetWindowHandle(nullptr):0;
    }
    static void* plugin(){
        static void* value=dlopen("libvclplug_genlo.so",RTLD_LAZY);
        return value;
    }
    // The module handle above lives for the process. Resolve each operation
    // once on first use, across all generated Weld adapters. Keep the
    // missing-symbol decision at the caller that knows the widget and form.
    static void* resolve251(const char* name) {
        auto* module=plugin();
        return module?dlsym(module,name):nullptr;
    }
    static void* meter_toggleHook251() {
        static void* const address=resolve251("sst251_meter_toggle_v1");
        return address;
    }
    static void* spinHook251() {
        static void* const address=resolve251("sst251_spin_v1");
        return address;
    }
    static void* calendarHook251() {
        static void* const address=resolve251("sst251_calendar_v1");
        return address;
    }
    static void* indicatorHook251() {
        static void* const address=resolve251("sst251_indicator_v1");
        return address;
    }
    static void* rangeHook251() {
        static void* const address=resolve251("sst251_range_v1");
        return address;
    }
    static void* multilineHook251() {
        static void* const address=resolve251("sst251_multiline_v1");
        return address;
    }
    int capture251(Part251& part,int operation) {
        if(&part!=stripCanvas) return part.operate(operation);
        // An embedded XmDrawingArea has a canvas binding, not a dialog
        // widget_binding251. Never pass its Widget as an ops.handle.
        using Capture=int(*)(canvas251*,int);
        static const auto capture=reinterpret_cast<Capture>(resolve251("sst251_canvas_capture_v1"));
        if(!capture || !part.surface) fail251(file,part.id,"embedded pointer capture");
        return capture(&part.surface->callbacks,operation);
    }
    static void* embedded_scrollHook251() {
        static void* const address=resolve251("sst251_embedded_scroll_v1");
        return address;
    }
    static void* stripHook251() {
        static void* const address=resolve251("sst251_strip_v1");
        return address;
    }
    static void* drag_sourceHook251() {
        static void* const address=resolve251("sst251_drag_source_v1");
        return address;
    }
    static void* drop_targetHook251() {
        static void* const address=resolve251("sst251_drop_target_v1");
        return address;
    }
    static void* resize_popupHook251() {
        static void* const address=resolve251("sst251_resize_popup");
        return address;
    }
    int result(int index){
        if(index<fields || size_t(index)>=rows.size()) return -1;
        int id=rows[index]->response;
        if(id!=RET_CANCEL && id!=RET_CLOSE && id!=RET_HELP) {
            for(int i=0;i<fields;++i) {
                if(rows[i]->kind==SPIN251 && rows[i]->typing) {
                    int status=change(this,i,nullptr,0);
                    if(status<=0) return RET_CANCEL;
                }
            }
        }
        return id;
    }
    void help(){
        if(file==u"<direct>") {
            if(auto* h=Application::GetHelp()) h->Start(parts.front().help,parent.get());
            return;
        }
        if(auto* h=Application::GetHelp()) h->Start(file.copy(0,file.lastIndexOf('.'))+"/"+dialogId,parent.get());
    }
    bool dispatchWizard(int id){

        for(auto& p:parts) if(p.kind==ACTION251 && p.response==id && p.click) {
            auto action=p.click;answerOverride=-1;
            action();return true;
        }
        return false;
    }
    void exposeParent251() {
        // Xt owns the transient on a separate X connection. Schedule one
        // repaint of the document and child windows on final dismissal.
        if(!popup && !embedded && parent && !parent->isDisposed())
            parent->Invalidate(::InvalidateFlags::Children);
    }
    int run(){
        using Fn=int(*)(unsigned long,const char*,item251*,int,int,int,int,change251,void*,layout251*);
        static auto fn=plugin()?reinterpret_cast<Fn>(dlsym(plugin(),"sst251_form_v32")):nullptr;
        while(fn && prepare()){
            running=true;
            if(trace()) std::fprintf(stderr,"owned251 sync %s fields=%d\n",OUStringToOString(file,RTL_TEXTENCODING_UTF8).getStr(),fields);
            int index=fn(handle(),caption.getStr(),items.data(),fields,items.size(),def,cancel,change,this,layout.data());
            if(index==REMOUNT251) {running=false;continue;}
            if(index>=0) exposeParent251();
            int answer=result(index);
            running=false;
            if(dispatchWizard(answer)) {
                if(answerOverride>=0) return answerOverride;
                continue;
            }
            if(answer!=RET_HELP) return answer;
            help();
        }
        return -1;
    }
    void complete(int id){
        if(drop) { auto end=drop; drop=nullptr; end(this); }
        exposeParent251();
        running=false;
        auto hold=std::move(owner);
        auto cb=std::move(callback);
        if(trace()) std::fprintf(stderr,"owned251 response=%d\n",id);
        if(cb) cb(id);
    }
    static void finish(void* ptr,int index) noexcept {
        auto& s=*static_cast<FormModel251*>(ptr);
        auto keep=s.owner;
        try {finishImpl(ptr,index);}
        catch(...) {
            std::fprintf(stderr,"weld251 failed native response callback\n");
            if(s.running) {try {s.complete(RET_CANCEL);} catch(...) {}}
        }
    }
    static void finishImpl(void* ptr,int index){
        auto& s=*static_cast<FormModel251*>(ptr);
        auto keep=s.owner;
        if(index==REMOUNT251 && s.running) {
            if(s.drop) {auto end=s.drop;s.drop=nullptr;end(&s);}
            s.running=false;
            auto cb=std::move(s.callback);
            s.owner.reset();
            if(!s.begin(keep,cb)) {
                std::fprintf(stderr,"weld251 failed to mount notebook page\n");
                cb(RET_CANCEL);
            }
            return;
        }
        const int id=s.result(index);
        if(!s.running) return;
        if(id==RET_HELP && !s.rows[index]->click){ s.help(); return; }
        if(id>=0 && (s.wizard || (index>=0 && size_t(index)<s.rows.size() && s.rows[index]->click))) {
            if(s.drop){auto end=s.drop;s.drop=nullptr;end(&s);}
            s.exposeParent251();
            s.running=false;
            auto cb=std::move(s.callback);s.owner.reset();
            if(s.dispatchWizard(id)) {
                if(s.answerOverride>=0) cb(s.answerOverride);
                else if(!s.begin(keep,cb)) cb(RET_CANCEL);
            } else cb(id);
            return;
        }
        s.complete(id<0?RET_CANCEL:id);
    }
    bool begin(std::shared_ptr<void> keep,const std::function<void(sal_Int32)>& cb){
        using Fn=drop251(*)(unsigned long,const char*,item251*,int,int,int,int,change251,void*,finish251,layout251*);
        static auto fn=plugin()?reinterpret_cast<Fn>(dlsym(plugin(),"sst251_begin_form_v32")):nullptr;
        if(!keep || !fn || !prepare()) return false;
        drop=fn(popupWindow?popupWindow:handle(),caption.getStr(),items.data(),fields,items.size(),def,cancel,change,this,finish,layout.data());
        if(!drop) return false;
        running=true; owner=std::move(keep); callback=cb;
        if(trace()) std::fprintf(stderr,"owned251 async %s fields=%d\n",OUStringToOString(file,RTL_TEXTENCODING_UTF8).getStr(),fields);
        return true;
    }
};
static std::unique_ptr<Container> parentContainer251(const std::shared_ptr<FormModel251>&,Part251&);
static void focusChild251(FormModel251& form,Part251& container) {
    for(auto& row:form.parts) {
        if(!row.enabled || !row.visible || row.ops.canFocus==0 || row.kind<0) continue;
        auto* ancestor=row.logicalParent;
        while(ancestor && ancestor!=&container && ancestor->visible && ancestor->enabled)
            ancestor=ancestor->logicalParent;
        if(ancestor!=&container) continue;
        if(row.ops.handle) {
            if(!row.operate(FOCUS251)) continue;
        } else if(row.ops.canFocus<0) {
            switch(row.kind) {
                case FIELD251: case CHECK251: case RADIO251: case LIST251: case SPIN251:
                case TOGGLE251: case MULTILINE251: case RANGE251: case COMBO251:
                case ACTION251: case PUSH251: case LINK251: case MENU251: break;
                default: continue;
            }
        }
        for(auto& item:form.parts) item.ops.focus=(&item==&row);
        return;
    }
}
void OwnedSizeGroup251::add_widget(weld::Widget* widget) {
    auto* peer=dynamic_cast<Peer251*>(widget);
    if(peer && !model->running) for(auto& row:model->parts) if(peer->part251()==&row) {
        if(std::find(group.members.begin(),group.members.end(),&row)==group.members.end())
            group.members.push_back(&row);
        return;
    }
    fail251(model->file,OUString(),__func__);
}
#include "drag-source251.hxx"
#include "embedded-scroll251.hxx"
#include "embedded-strip251.hxx"
// Compare the resolved UI resource before using the generated definition.
// An alternate installation or a local override is still native Motif XML.
// No cache survives a change of resource, and no optional form is opened.
static bool sameInterim251(const OUString& root, const OUString& file, size_t length,
                           const unsigned char* pieces, size_t count,
                           const unsigned short* offsets, const char* literals) {
    osl::File input(root + file);
    sal_uInt64 size = 0;
    if(input.open(osl_File_OpenFlag_Read)!=osl::File::E_None ||
       input.getSize(size)!=osl::File::E_None)
        fail251(file,OUString(),"open interim UI");
    if(size!=length) return false;
    char bytes[1024];
    std::string_view remaining;
    for(size_t i=0;i<count;++i) {
        std::string_view piece(literals+offsets[pieces[i]]);
        while(!piece.empty()) {
            if(remaining.empty()) {
                const auto n=std::min(sizeof(bytes),length);
                sal_uInt64 got=0;
                if(!n || input.read(bytes,n,got)!=osl::File::E_None || got!=n)
                    fail251(file,OUString(),"read interim UI");
                remaining={bytes,n};
                length-=n;
            }
            const auto used=std::min(piece.size(),remaining.size());
            if(std::memcmp(remaining.data(),piece.data(),used)!=0) return false;
            piece.remove_prefix(used);
            remaining.remove_prefix(used);
        }
    }
    return length==0 && remaining.empty();
}

static Part251& interimChild251(FormModel251& m, size_t parent, const OUString& type,
                                const OUString& id, bool focus, bool visible, int left) {
    auto& p=m.parts.emplace_back();
    p.type=type; p.id=id;
    p.logicalParent=p.parent=&m.parts[parent];
    while(p.parent && p.parent->kind<0) p.parent=p.parent->parent;
    p.help=m.file.copy(0,m.file.lastIndexOf('.')) + "/" + id;
    p.layout.cell[0]=left;
    p.layout.span[0]=p.layout.span[1]=1;
    p.layout.width=p.layout.height=-1;
    p.ops.canFocus=focus;
    p.visible=visible;
    return p;
}
static void interimCombo251(Part251& p) {
    p.kind=COMBO251;
    p.combo=std::make_unique<ComboState251>();
    p.edit=std::make_unique<edit251>();
    p.ops.edit=p.edit.get();
    p.edit->editable=1; p.edit->columns=20;
}
#include "owned-adapters251.inc"
static std::unique_ptr<Container> parentContainer251(const std::shared_ptr<FormModel251>& form,Part251& child) {
    if(child.logicalParent)
        return std::make_unique<OwnedContainer251>(form,*child.logicalParent);
    if(form->pageHost)
        if(auto outer=form->pageOwner.lock())
            return std::make_unique<OwnedContainer251>(outer,*form->pageHost);
    return nullptr;
}
MessageDialog* directMessage251(vcl::Window* parent,const Prompt251& stock,const OUString& text) {
    auto m=std::make_shared<FormModel251>();
    m->parent=parent;m->file=u"<direct>"_ustr;m->title=stock.title;
    auto& top=m->parts.emplace_back();
    top.type=u"GtkMessageDialog"_ustr;top.id=m->dialogId=u"message"_ustr;
    m->initMessage(top,text,OUString(),stock.kind);
    m->addStandard(top,stock);
    return new OwnedMessageDialog251(m,top);
}
std::unique_ptr<Builder> buildPage251(OwnedContainer251& container,const OUString& root,const OUString& file) {
    auto outer=container.pageModel251();
    auto& page=container.pagePart251();
    const bool fixed=page.kind==PAGE251 || page.type==u"WizardPage";
    if(!fixed || page.content.expired()) {
        MotifTree251 tree(root,file);
        auto inner=std::make_shared<FormModel251>();
        inner->root=root;inner->file=file;inner->parent=outer->parent;
        if(!tree.nodes.empty()) {
            const auto& type=tree.nodes.front().type;
            inner->embedded=type==u"GtkBox" || type==u"GtkGrid" || type==u"GtkFrame";
        }
        if((inner->embedded || !fixed) && inner->parse(tree)) {
            if(inner->embedded) {
                if(!fixed) {
                    bool visible=page.visible;
                    outer->materialize251(page);
                    page.visible=visible;
                    outer->panelsChanged=true;
                }
                inner->pageOwner=outer;inner->pageHost=&page;page.content=inner;
            }
            return std::make_unique<OwnedBuilder251>(inner);
        }
    }
    fail251(file,page.id,"buildPage");
}
std::unique_ptr<Builder> tryForm251(vcl::Window* parent,const OUString& root,const OUString& file,bool interim=false){
    auto model=std::make_shared<FormModel251>();
    model->file=file;
    if(interim && parent && interimParts251(*model,root)) {
        model->root=root; model->parent=parent;
        return std::make_unique<OwnedBuilder251>(model);
    }
    MotifTree251 tree(root,file);
    if(interim && !tree.nodes.empty()) {
        const auto& type=tree.nodes.front().type;
        if(type==u"GtkBox" || type==u"GtkGrid" || type==u"GtkFrame") {
            if(!parent) return {};
            model->embedded=model->interimHost=true;
        }
    }
    if(!model->parse(tree)) {
        if(FormModel251::trace()) std::fprintf(stderr,"owned251 unsupported %s\n",OUStringToOString(file,RTL_TEXTENCODING_UTF8).getStr());
        return {};
    }
    model->root=root; model->file=file; model->parent=parent;
    return std::make_unique<OwnedBuilder251>(model);
}
}
}
