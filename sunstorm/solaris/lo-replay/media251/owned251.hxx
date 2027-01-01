// Private Motif Weld form model.
#include <osl/file.hxx>
#include <cstring>
#include "form251.h"
#include "scroll251.h"
#include <vcl/syschild.hxx>
#include <vcl/idle.hxx>
#include <vcl/commandevent.hxx>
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
#include "entry-tree-choice251.hxx"
#include "hierarchy251.hxx"
#include "selection251.hxx"
#include "columns251.hxx"
#include "style-owned251.hxx"
#include "local-window251.hxx"
static sal_uInt16 inputMods251(unsigned state) {
    return (state&1?KEY_SHIFT:0)|(state&4?KEY_MOD1:0)|(state&8?KEY_MOD2:0)|(state&64?KEY_MOD3:0);
}
static KeyEvent inputKey251(const input251& e) {
    OUString text=e.length?OStringToOUString(OString(e.text,e.length),osl_getThreadTextEncoding()):OUString();
    return KeyEvent(text.isEmpty()?0:text[0],vcl::KeyCode(localKey251(e.key),inputMods251(e.state)));
}
static MouseEvent inputMouse251(const input251& e) {
    sal_uInt16 buttons=(e.button==1 || (e.state&256)?MOUSE_LEFT:0) |
        (e.button==2 || (e.state&512)?MOUSE_MIDDLE:0) | (e.button==3 || (e.state&1024)?MOUSE_RIGHT:0);
    return MouseEvent(Point(e.x,e.y),e.clicks,MouseEventModifiers::NONE,buttons,inputMods251(e.state));
}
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
    int eventRow=-1,itemCursor=-1;
    bool hoverChange=false;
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
    bool rtl=false,listBound=false;
    void* cursorData=nullptr;
    int stripIcon=0;
    bool managedScroll=false,commandsDirty=false;
    VclPolicyType policies[2]={VclPolicyType::AUTOMATIC,VclPolicyType::AUTOMATIC};
    PartSignal251<> notifyScroll;
    int scrollingAxis=-1;
    void packPolicies251() {
        auto bits=[](VclPolicyType v) {
            return v==VclPolicyType::NEVER?AXIS_HIDE251:
                   v==VclPolicyType::ALWAYS?AXIS_SHOW251:AXIS_AUTO251;
        };
        layout.count=bits(policies[0]) | (bits(policies[1])<<2);
    }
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
    OString bytes,tipBytes,toolTipBytes;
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
               range.value<=range.upper-range.size && (kind!=SCROLL251 || range.size>0);
    }
    double step251(double value,double step,double minimum,double maximum) const {
        bool wrapSpin=spinState251().wrapSpin;
        if(wrapSpin && direction>0 && value>=maximum) return minimum;
        if(wrapSpin && direction<0 && value<=minimum) return maximum;
        if(!direction) return value;
        if((direction==2 || direction==-2) && spinState251().jump>0) step=spinState251().jump;
        return direction>0?value+step:value-step;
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
    void invalidateOptions251() {
        if(optionsChanged) return;
        if(ops.handle && !operate(COMMANDUPDATE251))
            throw css::uno::RuntimeException(u"Cannot queue Motif row refresh"_ustr);
        optionsChanged=true;
    }
    bool defaultPush=false,cancelPush=false;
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
    virtual int subscriptions251() const {return 0;}
    virtual bool dispatchInput251(const input251&) {return false;}
    virtual bool allowHelp251(Widget*) {return true;}
    virtual bool jumpPage251(const OUString&) {return false;}
    virtual bool comboPopup251() {return false;}
    virtual bool filtersEntry251() const {return false;}
    virtual bool filterEntry251(OUString&) {return true;}
    virtual bool entryActivate251() {return false;}
    virtual void editEvent251(const celledit251&) {}
    virtual bool supported251() const {return true;}
    virtual bool detachPage251(FormModel251*,Part251*) {return false;}
    virtual FormModel251* formModel251() const {return nullptr;}
    virtual std::shared_ptr<FormModel251> containerModel251() const {return {};}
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
    // Generic interim controls have a clipped child shell, never a modal
    // owner. The builder owns the model during the entire native mount.
    std::weak_ptr<FormModel251> inlineOwner;
    bool inlinePanel=false,panelFailed=false;
    void queuePanel251();
    void endPanel251() {
        running=false;
        if(drop) {auto end=drop;drop=nullptr;end(this);}
    }
    void disposePanel251() {
        endPanel251();
        strip.disposeAndClear();
        inlinePanel=false;
    }
    int stripStart=0,stripEnd=0;
    Part251 *stripCanvas=nullptr,*stripView=nullptr;
    metric_scope251 measurements{};
    ~FormModel251(){
        if(inlinePanel) endPanel251();
        strip.disposeAndClear();
        if(measurements.release) measurements.release(measurements.data);
    }
    Size measure251(const Part251& part,const OUString& text) {
        using Extent=int(*)(metric_scope251*,void*,int,const char*,const char*,int*,int*);
        static const auto extent=reinterpret_cast<Extent>(resolve251("sst251_text_extent_v1"));
        OString bytes;
        int width=0,height=0;
        const char* pattern=part.ops.style?part.ops.style->pattern:nullptr;
        if(!controlText251(part,text,bytes) &&
           !(part.kind==COMBO251 && optionLabel251(text,bytes,nullptr)))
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
#include "wizard-model251.inc"
    std::weak_ptr<FormModel251> pageOwner;
    Part251* pageHost=nullptr;
#include "fragment-model251.inc"
    bool panelsChanged=false;
    void prepareInput251() {
        // Aggregate once per mount. Several Weld wrappers may share a part.
        for(auto& p:parts) {
            p.ops.inputFlags&=INITIAL251;
            if(p.kind==FIELD251 || p.kind==SPIN251 || p.kind==COMBO251) p.layout.count=0;
        }
        for(auto* peer:peers) {
            auto& p=*peer->part251();
            p.ops.inputFlags|=peer->subscriptions251();
            if((p.kind==FIELD251 || p.kind==SPIN251 || p.kind==COMBO251) && peer->filtersEntry251())
                p.layout.count=1;
        }
    }
    void listen251(Part251& p) {
        int flags=p.ops.inputFlags&INITIAL251;
        for(auto* peer:peers) if(peer->part251()==&p) flags|=peer->subscriptions251();
        if(p.ops.inputFlags==flags) return;
        p.ops.inputFlags=flags;
        if(p.ops.handle && !p.operate(LISTEN251)) fail251(file,p.id,"native input binding");
    }
    bool visible251(const Part251& part) const {
        // get_visible() reports the local flag. is_visible() also depends
        // on the enclosing notebook, expander and embedded page hosts.
        for(auto* p=&part;p;p=p->logicalParent) {
            if(!p->visible || p->detached) return false;
            if(p!=&part && p->kind==EXPAND251 && !p->active) return false;
            if(p->type==u"WizardPage") {
                if(!wizard || wizard->layout.value<0 ||
                   size_t(wizard->layout.value)>=wizard->pages.size() ||
                   wizard->pages[wizard->layout.value]!=p) return false;
            }
            if(p->kind==PAGE251) {
                auto* book=p->parent;
                if(!book || book->kind!=BOOK251) return false;
                int i=book->layout.value;
                if(i<0 || size_t(i)>=book->pages.size() || book->pages[i]!=p) return false;
            }
        }
        if(auto outer=pageOwner.lock())
            return pageHost && (fragment || pageHost->content.lock().get()==this) && outer->visible251(*pageHost);
        return !pageHost && (running || window.session);
    }
    bool mounted251() const {
        if(inlinePanel || window.session || running) return true;
        if(auto outer=pageOwner.lock()) return outer->mounted251();
        return false;
    }
    void layoutChanged251() {
        if(mounted251()) requestMount251();
    }
    void requestMount251() {
        panelsChanged=true;
        if(auto outer=pageOwner.lock()) {outer->requestMount251();return;}
        if(inlinePanel) {queuePanel251();return;}
        if(popup && running) {
            auto* top=find(dialogId);
            if(!top || !top->operate(FORMRELAYOUT251)) fail251(file,dialogId,"popup layout");
            return;
        }
        if(window.session && (!window.invoke || !window.invoke(window.session,WREMOUNT251)))
            fail251(file,dialogId,"native dialog page change");
    }
    // InterimToolbarPopup lends the single popover subtree to a separate
    // clipping window. Keep the original model for IDs, signals and state.
    // The flattened popover itself contributes no native row.
    bool lendPopup251(Part251& host,const std::shared_ptr<FormModel251>& child,
                      Part251& top,Part251& row,bool attach) {
        if(!inlinePanel || &host!=find(dialogId) || host.kind!=GROUPBOX251 ||
           !child || child.get()==this || !child->popup || child->running ||
           &top!=child->find(child->dialogId) || row.logicalParent!=&top ||
           child->children251(top).size()!=1) return false;
        if(attach) {
            auto owner=inlineOwner.lock();
            if(owner.get()!=this || child->pageHost || child->fragment ||
               !host.content.expired() || fragments || !children251(host).empty()) return false;
            child->pageOwner=owner;
            child->pageHost=&host;
            host.content=child;
        } else {
            if(child->pageHost!=&host || child->pageOwner.lock().get()!=this ||
               host.content.lock()!=child) return false;
            host.content.reset();
            child->pageHost=nullptr;
            child->pageOwner.reset();
        }
        layoutChanged251();
        return true;
    }
    void releasePanel251() {
        auto outer=pageOwner.lock();
        if(!outer || !pageHost || pageHost->kind==PAGE251 || pageHost->type==u"WizardPage") return;
        // SetOptimalSize constructs the next panel before deleting the
        // preceding one. Never detach its replacement.
        if(pageHost->content.lock().get()==this) {
            pageHost->content.reset();
            outer->requestMount251();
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
        // Mounts append contiguous intervals. A data form can contribute
        // one pair of controls per column, each in its own builder.
        auto it=std::upper_bound(mounted.begin(),mounted.end(),i,
            [](size_t row,const MountedPage& page){return row<page.limit;});
        return it!=mounted.end() && i>=it->first?*it->model:*this;
    }
    bool mountPage(Part251& host) {
        return mountChild251(host,host.content.lock());
    }
    bool mountChild251(Part251& host,const std::shared_ptr<FormModel251>& child) {
        if(!child || child->pageHost!=&host) return false;
        for(auto* peer:child->peers) if(!peer->supported251()) return false;
        std::vector<Part251*> local;
        child->prepareInput251();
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
        part.kind=GROUPBOX251;
        for(auto& p:parts) {
            auto* node=p.logicalParent;
            while(node && node->kind<0) node=node->logicalParent;
            if(node==&part) p.parent=node;
        }
        layoutChanged251();
    }
    void state251(Part251& p,bool visibility,bool value) {
        // A flattened container needs its own Xt parent as soon as it
        // controls its children. Hidden rows are absent from the wire.
        if(!embedded && &p==find(dialogId)) {
            int v=value;
            if(p.ops.handle && !p.operate(visibility?FORMVISIBLE251:SENSITIVE251,&v))
                fail251(file,p.id,"dialog state");
            return;
        }
        if(p.kind<0 && (p.type==u"GtkBox" || p.type==u"GtkButtonBox" ||
                       p.type==u"GtkViewport" || p.type==u"GtkFrame")) {
            materialize251(p);
            return;
        }
        if(visibility) {
            if(p.kind>=0 && !p.detached) layoutChanged251();
        } else if(p.ops.handle) {
            int v=value;
            if(!p.operate(SENSITIVE251,&v)) fail251(file,p.id,"control sensitivity");
        }
    }
    void commandsChanged251(Part251& source,bool structural=false) {
        if(structural && source.commands) source.commands->cancelMenu251();
        if(!mounted251()) return;
        // A standalone GtkMenu and its cascade may share one command tree.
        // Only the mounted owner has an Xt pane, including for nested items.
        for(auto& p:parts) {
            if(!p.ops.handle || p.kind!=TOOLS251 ||
               !p.commands || !p.commands->contains251(source.commands.get())) continue;
            if(structural) {requestMount251();return;}
            if(p.commandsDirty) continue;
            p.commandsDirty=true;
            if(!p.operate(COMMANDUPDATE251)) fail251(file,p.id,"native command update");
        }
    }
    void publish251(Part251& p,bool caption=false) {
        if(!p.ops.handle) return;
        if(p.ranged() && !p.validRange()) return; // setters can arrive before the range
        if(caption && !displayText251(p,p.text,p.bytes)) fail251(file,p.id,"control caption");
        controlvalue251 v{caption?p.bytes.getStr():nullptr,
            p.kind==METER251?int(std::clamp(p.percent,0.0,100.0)):p.mixed?2:int(p.active)};
        if(!p.operate(CONTROLVALUE251,reinterpret_cast<int*>(&v)))
            fail251(file,p.id,"native control update");
        if(caption) p.dirtyText=false;
    }
    void label251(Part251& p,const OUString& text) {
        if(p.text==text) return;
        p.text=text;p.dirtyText=true;
        publish251(p,true);
    }
    void activate(Part251& p,bool value,bool mixed=false) {
        p.mixed=mixed;
        if(value && p.kind==RADIO251)
            for(auto& q:parts) if(&q!=&p && q.kind==RADIO251 && q.group==p.group && q.active) {
                q.active=false;q.dirtyState=true;
                publish251(q);
            }
        p.active=value;p.dirtyState=true;
        publish251(p);
    }
    void response251(int id) {
        if(!running) {answerOverride=id;return;}
        if(owner) {complete(id);return;}
        // A synchronous dialog can be ended from any controller callback.
        // Leave the Xt stack intact until its event dispatch unwinds.
        if(!window.session || !window.invoke || !window.invoke(window.session,WRESPONSE251))
            fail251(file,dialogId,"synchronous Motif response");
        answerOverride=id;
    }
    void setDefault251(int id) {
        defaultId=id;
        if(!window.session) return;
        def=-1;
        for(int i=fields;id>=0 && i<int(rows.size());++i)
            if(rows[i]->response==id) {def=i;break;}
        // buttonIndex is borrowed for the duration of a synchronous request.
        int saved=window.buttonIndex;
        window.buttonIndex=def;
        bool ok=window.invoke && window.invoke(window.session,WDEFAULT251);
        window.buttonIndex=saved;
        if(!ok) fail251(file,dialogId,"Motif default response");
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
            roadmap=std::make_unique<Roadmap251>();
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
                for(const auto& [key,value]:n.props) {
                    if(key==u"visible" && value==u"True") continue;
                    if(key!=u"mode") return false;
                    if(value==u"single" || value==u"browse") {
                        parentPart->selection.reset();
                        continue;
                    }
                    if(value!=u"multiple" && value!=u"none") return false;
                    auto mode=std::make_unique<Selection251>();
                    mode->wire.mode=value==u"multiple"?MULTI251:NOSEL251;
                    mode->wire.dirty=1;
                    parentPart->selection=std::move(mode);
                }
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
                    if(n.props.count(u"can-focus"_ustr))
                        combo.ops.canFocus=property251(n.props,u"can-focus"_ustr)==u"True";
                    if(n.props.count(u"truncate-multiline"_ustr))
                        combo.layout.value=property251(n.props,u"truncate-multiline"_ustr)==u"True";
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
            // A pane or tab is a presentation slot. Keep the actual
            // child and its own layout (e.g. the Formula notebook inside
            // a splitter, or the scrollable page in the Print dialog).
            if(parentPart && (parentPart->kind==BOOK251 || parentPart->kind==SPLIT251)) {
                auto& container=*parentPart;
                auto& slot=parts.emplace_back();
                slot.logicalParent=slot.parent=&container;
                slot.type=u"GtkBox"_ustr;
                if(container.kind==BOOK251) {
                    size_t i=container.pages.size();
                    if(i>=n.parent->tabs.size()) return false;
                    slot.kind=PAGE251;
                    slot.tab=n.parent->tabs[i].first;
                    slot.text=n.parent->tabs[i].second;
                } else slot.kind=PANE251;
                container.pages.push_back(&slot);
                parentPart=&slot;
            }
            n.partIndex=parts.size();
            auto& p=parts.emplace_back();
            p.id=n.id; p.type=n.type;
            if(n.parent) {
                p.logicalParent=p.parent=parentPart;
                if(!p.parent) return false;
                while(p.parent && p.parent->kind<0) p.parent=p.parent->parent;
            }
            // A page builder owns its root container. Flattening it drops
            // all first-level grid attachments (e.g. Character / Font).
            // An interim strip, by contrast, already has a native host.
            const bool pageRoot=&n==&top && embedded && !interimHost;
            if(&n==&top && !pageRoot) {
                if(top.type==u"GtkMessageDialog" && !parseMessage(p,top,!tree.responses.empty())) return false;
                continue;
            }
            auto& props=n.props;
            p.help=helpRoot+"/"+p.id;
            p.layout.cell[0]=property251(n.packing,u"left-attach"_ustr).toInt32();
            p.layout.cell[1]=property251(n.packing,u"top-attach"_ustr).toInt32();
            p.layout.span[0]=std::max(1,int(property251(n.packing,u"width"_ustr).toInt32()));
            p.layout.span[1]=std::max(1,int(property251(n.packing,u"height"_ustr).toInt32()));
            auto cellAlign=[](const OUString& value) {
                if(value==u"start") return CELL_START251;
                if(value==u"center") return CELL_CENTER251;
                if(value==u"end") return CELL_END251;
                if(value==u"baseline") return CELL_BASELINE251;
                return CELL_FILL251;
            };
            p.layout.align=cellAlign(property251(props,u"halign"_ustr)) |
                           (cellAlign(property251(props,u"valign"_ustr))<<4);
            if(parentPart && parentPart->type==u"GtkBox" &&
               property251(n.packing,u"expand"_ustr)==u"True") {
                p.layout.grow|=parentPart->layout.vertical?GROW_Y251:GROW_X251;
                if(parentPart->kind<0 && parentPart->logicalParent) {
                    materialize251(*parentPart);
                    p.parent=parentPart;
                }
            }
            if(property251(props,u"hexpand"_ustr)==u"True") p.layout.grow|=GROW_X251;
            if(property251(props,u"vexpand"_ustr)==u"True") p.layout.grow|=GROW_Y251;
            p.ops.start=property251(props,u"margin-start"_ustr).toInt32();
            p.ops.end=property251(props,u"margin-end"_ustr).toInt32();
            p.ops.top=property251(props,u"margin-top"_ustr).toInt32();
            p.ops.bottom=property251(props,u"margin-bottom"_ustr).toInt32();
            p.tip=property251(props,u"tooltip-text"_ustr);
            p.accessibleName=property251(n.atk,u"AtkObject::accessible-name"_ustr);
            p.description=property251(n.atk,u"AtkObject::accessible-description"_ustr);
            p.layout.width=props.count(u"width-request"_ustr)?property251(props,u"width-request"_ustr).toInt32():-1;
            p.layout.height=props.count(u"height-request"_ustr)?property251(props,u"height-request"_ustr).toInt32():-1;
            if(props.count(u"can-focus"_ustr)) p.ops.canFocus=property251(props,u"can-focus"_ustr)==u"True";
            p.ops.inputFlags=property251(props,u"has-focus"_ustr)==u"True";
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
                    auto policy=[](const OUString& value) {
                        return value==u"never"?VclPolicyType::NEVER:
                               value==u"always"?VclPolicyType::ALWAYS:VclPolicyType::AUTOMATIC;
                    };
                    p.policies[0]=policy(horizontal);
                    p.policies[1]=policy(vertical);
                    p.packPolicies251();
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
                if(n.type==u"GtkGrid") {
                    p.kind=GRID251;
                    auto spacing=[&](const OUString& key) {
                        auto it=props.find(key);
                        if(it==props.end()) return 0;
                        int v=it->second.toInt32();
                        return v<0 || v>32766?-1:v+1;
                    };
                    p.layout.value=spacing(u"column-spacing"_ustr);
                    p.layout.count=spacing(u"row-spacing"_ustr);
                    if(p.layout.value<0 || p.layout.count<0) return false;
                    if(property251(props,u"column-homogeneous"_ustr)==u"True") p.layout.hidden|=GROW_X251;
                    if(property251(props,u"row-homogeneous"_ustr)==u"True") p.layout.hidden|=GROW_Y251;
                } else if(n.type==u"GtkBox" || n.type==u"GtkButtonBox") {
                    auto it=props.find(u"spacing"_ustr);
                    if(it!=props.end()) {
                        int gap=it->second.toInt32();
                        if(gap<0 || gap>32766) return false;
                        p.layout.count=gap+1;
                    }
                    // Preserve row orientation, explicit spacing and page
                    // boundaries. Action buttons live on their own board.
                    if(property251(props,u"homogeneous"_ustr)==u"True")
                        p.layout.hidden=p.layout.vertical?GROW_Y251:GROW_X251;
                    if(n.type==u"GtkBox" && (pageRoot || !p.layout.vertical || p.layout.count ||
                        p.layout.grow || p.layout.align || p.layout.hidden))
                        p.kind=GROUPBOX251;
                }
                if(parentPart && (parentPart->kind==PANE251 || parentPart->kind==PAGE251) && n.type==u"GtkBox")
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
                if(!meter_toggleHook251()) return false;
                p.kind=n.type==u"GtkToggleButton"?TOGGLE251:METER251;
                if(p.kind==METER251) {
                    if(props.count(u"image"_ustr)) return false;
                    bool level=n.type==u"GtkLevelBar";
                    double low=level?property251(props,u"min-value"_ustr).toDouble():0.0;
                    double high=level && props.count(u"max-value"_ustr)?
                        property251(props,u"max-value"_ustr).toDouble():1.0;
                    double value=property251(props,level?u"value"_ustr:u"fraction"_ustr).toDouble();
                    if(!(high>low) || !std::isfinite(high-low) || !std::isfinite(value)) return false;
                    p.percent=100.0*((std::clamp(value,low,high)-low)/(high-low));
                    p.layout.vertical=property251(props,u"orientation"_ustr)==u"vertical";
                    p.layout.value=property251(props,u"inverted"_ustr)==u"True";
                    p.layout.count=property251(props,u"show-text"_ustr)==u"True";
                }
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
                    // The Weld scroller borrows this child's Motif bars.
                    // Keep the parent for controller events and packing.
                    if(p.layout.width<=0) p.layout.width=parentPart->layout.width;
                    if(p.layout.height<=0) p.layout.height=parentPart->layout.height;
                }
                p.kind=LIST251;
                // Gtk search-column indexes the source store, not Weld's
                // displayed columns. Search the first visible text cell.
                p.layout.hidden=property251(props,u"enable-search"_ustr)==u"False";
                if(property251(props,u"show-expanders"_ustr)==u"False")
                    p.layout.count|=LIST_NO_EXPANDERS251;
                if(n.type==u"GtkIconView") {
                    int cols=property251(props,u"columns"_ustr).toInt32();
                    int size=property251(props,u"item-width"_ustr).toInt32();
                    if(cols < -1 || cols>1024 || size < -1 || size>4096) return false;
                    p.layout.count=LIST_ICONS251 | (std::max(cols,0)<<LIST_COLUMNS_SHIFT251);
                    p.layout.vertical=size>0?size:(cols>0?24:64);
                }
                if(property251(props,u"hover-selection"_ustr)==u"True")
                    p.layout.count|=LIST_HOVER251;
                if(property251(props,u"activate-on-single-click"_ustr)==u"True")
                    p.layout.count|=LIST_SINGLE_CLICK251;
                const auto& mode=property251(props,u"selection-mode"_ustr);
                if(!mode.isEmpty() && mode!=u"single" && mode!=u"browse") {
                    if(mode!=u"multiple" && mode!=u"none") return false;
                    p.selection=std::make_unique<Selection251>();
                    p.selection->wire.mode=mode==u"multiple"?MULTI251:NOSEL251;
                    p.selection->wire.dirty=1;
                }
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
                const auto& wrap=property251(props,u"wrap-mode"_ustr);
                if(!wrap.isEmpty() && wrap!=u"none" && wrap!=u"word" &&
                   wrap!=u"word-char" && wrap!=u"char") return false;
                p.layout.value=!wrap.isEmpty() && wrap!=u"none";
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
                } else {
                    p.kind=PUSH251;
                    p.defaultPush=property251(props,u"has-default"_ustr)==u"True";
                    p.cancelPush=n.parent->type==u"GtkButtonBox" && p.id==u"cancel";
                }
            } else if(n.type==u"GtkButton"){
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
            if(p.kind==LABEL251) {
                auto& justify=property251(props,u"justify"_ustr);
                auto x=props.find(u"xalign"_ustr);
                if(x!=props.end()) {
                    double ratio=x->second.toDouble();
                    p.layout.value=ratio>=0.75?CELL_END251:ratio>=0.25?CELL_CENTER251:CELL_START251;
                } else if(justify==u"right") p.layout.value=CELL_END251;
                else if(justify==u"center") p.layout.value=CELL_CENTER251;
            }
            if((p.kind==LABEL251 || p.kind==CHECK251 || p.kind==RADIO251 || p.kind==LINK251)
               && property251(props,u"wrap"_ustr)==u"True") {
                if(!p.style) p.style=std::make_unique<Style251>();
                p.ops.style=&p.style->native;
                p.ops.style->wrap=1;
            }
            if(property251(props,u"use-markup"_ustr)==u"True" || (p.mixed && p.kind!=CHECK251) ||
               property251(props,u"use-stock"_ustr)==u"True") return false;
            if(p.kind==FIELD251 || p.kind==SPIN251 || p.kind==COMBO251)
                p.layout.value=property251(props,u"truncate-multiline"_ustr)==u"True";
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
            p.text=(p.kind==FIELD251 || p.kind==MULTILINE251 || p.kind==METER251)?property251(props,u"text"_ustr):BuilderUtils::convertMnemonicMarkup(property251(props,u"label"_ustr));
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
        // Controller-driven dialogs can have only push buttons, or no
        // action row at all (progress and modeless document tools).
        return (embedded || popup)?actions==0:size_t(actions)==tree.responses.size();
    }
    static bool encode(const OUString& text,OString& out){
        auto enc=osl_getThreadTextEncoding();
        out=OUStringToOString(text,enc);
        return out.indexOf(char(0))<0 && OStringToOUString(out,enc)==text;
    }
    static const char* tooltip251(void* data,int row) noexcept {
        auto& part=*static_cast<Part251*>(data);
        try {
            if(row>=0 && part.kind==TOOLS251 && part.commands) {
                auto* item=part.commands->at(row);
                if(!item || !item->visible || item->kind==1 || item->kind==4) return nullptr;
                const auto& text=!item->tip.isEmpty()?item->tip:
                    !item->accessible.isEmpty()?item->accessible:item->label;
                if(!text.isEmpty())
                    return encode(text,part.toolTipBytes)?part.toolTipBytes.getStr():nullptr;
            }
            if(row>=0 && part.tree) {
                auto& h=*part.tree;
                if(size_t(row)<h.visible.size() && h.visible[row]<h.size()) {
                    auto& d=h.nodes[h.visible[row]].decor;
                    if(d) {
                        auto& label=d->tip.isEmpty()?d->accessible:d->tip;
                        if(!label.isEmpty()) return encode(label,h.tooltip)?h.tooltip.getStr():nullptr;
                    }
                }
            }
            if(part.tip.isEmpty()) return nullptr;
            if(part.tipBytes.isEmpty() && !encode(part.tip,part.tipBytes)) {
                part.tipBytes.clear();
                return nullptr;
            }
            return part.tipBytes.getStr();
        } catch(...) {return nullptr;}
    }
    static void setTip251(Part251& p) {
        p.ops.tip=p.kind==TOOLS251 || p.ops.art || !p.tip.isEmpty()?tooltip251:nullptr;
        if(p.ops.tip) p.ops.artOwner=&p;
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
        if(!p.mask) return controlText251(p,text,bytes);
        bytes=OString(std::string(text.getLength(),'*').c_str());
        return true;
    }
#include "combo-pack251.inc"
    static bool packOptions(Part251& p,item251& item){
        if(p.kind==COMBO251) return packCombo251(p,item);
        const bool icons=(p.layout.count&LIST_ICONS251)!=0;
        if(icons && !p.tree) {
            p.tree=std::make_unique<Hierarchy251>();
            p.tree->nodes.resize(p.options.size());
        }
        if(p.selection) p.selection->wire.dirty=1;
        if(p.columns) p.columns->prepare(p.layout);
        OStringBuffer rows;
        bool indicators=false;
        auto marker=[](int state,bool radio) {
            return MARK_CELL251 | (radio?MARK_RADIO251:0) |
                (state==TRISTATE_TRUE?MARK_ON251:state==TRISTATE_INDET?MARK_MIXED251:0);
        };
        auto render=[](void* data,int row,int col,int size,rowstyle251* style)->canvas251* {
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
                hit.branch=p.tree->expanders && p.tree->branch(i)?
                    (node.open?MARK_OPEN251:MARK_CLOSED251):0;
                hit.disabled=node.disabled;
                hit.image=node.decor && node.decor->hasImage(0);
                hit.toggle=!node.separator && (p.tree->toggle || node.toggle);
                if(hit.branch) {rows.append("    ");indicators=true;}
                if(hit.toggle) {
                    hit.toggle|=marker(node.state,p.tree->radio);
                    rows.append("    ");indicators=true;
                }
                if(node.separator && !icons) rows.append("----------------");
                else if(!icons && hit.image &&
                    (!p.layout.ncols || p.layout.columns[0].visible)) rows.append("      ");
            }
            if(p.layout.ncols) {
                rows.append(char(0)); // end expander and toggle prefix
                for(int col=0;col<p.layout.ncols;++col) {
                    const auto* cells=p.tree?p.tree->nodes[i].cells.get():nullptr;
                    auto* cell=cells && col<int(cells->size())?&(*cells)[col]:nullptr;
                    bool toggle=cell && cell->toggle && !p.tree->nodes[i].separator;
                    int align=cell && cell->align>=0?cell->align+1:0;
                    rows.append(char(align | (toggle?marker(cell->state,p.columns->specs[col].radio):0)));
                    if(toggle) {
                        if(p.layout.columns[col].visible) {
                            p.tree->hits[j].toggle|=2;
                            indicators=true;
                        }
                        rows.append("    ");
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
        if(p.tree && (icons || p.tree->decorated || indicators)) {
            p.ops.artOwner=&p;
            p.ops.art=render;
            setTip251(p);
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
#include "list-search251.inc"
    bool prepare(){
        if(running || Application::GetDialogCancelMode()!=DialogCancelMode::Off ||
           !encode(title,caption)) return reject251("dialog state or caption encoding");
        for(auto* peer:peers) if(!peer->supported251()) return reject251("event handlers",peer->part251());
        prepareInput251();
        listSearch.reset();
        rows.clear(); items.clear(); def=cancel=-1;
        collect251(rows,false);
        mounted.clear();
        panelsChanged=false;
        if(wizard) {
            int index=wizard->layout.value;
            if(index<0 || index>=int(wizard->pages.size())) return reject251("wizard page",wizard);
            auto& page=*wizard->pages[index];
            roadmap->assemble(*wizard,page,rows);
            if(!mountPage(page)) return reject251("wizard mount",&page);
            if(!page.text.isEmpty() && !encode(title+u" - "_ustr+page.text,caption)) return reject251("wizard title",&page);
        }
        // Appending an active page can introduce another notebook.
        for(size_t i=0;i<rows.size();++i) {
            auto& page=*rows[i];
            if(page.kind==GRID251 || page.kind==GROUPBOX251) {
                auto& origin=rowModel(i);
                if(origin.fragments) {
                    auto range=origin.fragments->equal_range(&page);
                    for(auto it=range.first;it!=range.second;++it) {
                        auto child=it->second.lock();
                        if(!child || !child->fragment || !mountChild251(page,child))
                            return reject251("fragment mount",&page);
                    }
                }
            }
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
        for(int i=0;i<fields;++i) {
            auto& row=*rows[i];
            if(row.kind!=PUSH251 || &rowModel(i)!=this || !row.click) continue;
            if(row.defaultPush && defaultId<0) def=i;
            if(row.cancelPush) cancel=i;
        }
        std::vector<Part251*> buttons;
        collect251(buttons,true);
        for(auto* button:buttons) {
            auto& p=*button;
            if(dialogId==u"ExplorerFileDialog" && (p.id==u"open" || p.id==u"cancel") && !p.click)
                return reject251("file action handler",&p);
            if(defaultId>=0 && p.response==defaultId) def=rows.size();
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
        if(!popup && cancel<0) cancel=NO_CANCEL_BUTTON251;
        if(rows.empty() || rows.size()>size_t(std::numeric_limits<int>::max())) return reject251("action roles or row count");
        layout.clear();
        for(auto* row:rows) row->layout.sizeGroup[0]=row->layout.sizeGroup[1]=0;
        assignSizes(sizeSets);
        for(auto& page:mounted) assignSizes(page.model->sizeSets);
        for(auto* p:rows) {
            auto& model=rowModel(layout.size());
            auto* parentRow=p->parent;
            if(!parentRow && model.pageHost)
                parentRow=model.pageHost->type==u"WizardPage"?roadmap->body:model.pageHost;
            p->layout.parent=-1;
            if(parentRow && p->kind!=ACTION251) {
                auto it=std::find(rows.begin(),rows.end(),parentRow);
                if(it==rows.end() || size_t(it-rows.begin())>=layout.size()) return reject251("parent ordering",p);
                p->layout.parent=it-rows.begin();
                // Resolve the flattened child list for this mount only.
                // A second child rules out a full-area attachment.
                if(parentRow->kind==GRID251 && !p->parent) {
                    // A dynamic panel has no XML packing in the host file.
                    for(int& span:p->layout.span) if(span<1) span=1;
                }
                if(parentRow->kind==VIEW251) {
                    auto& host=layout[p->layout.parent];
                    const bool first=host.hidden==0;
                    host.hidden=1; // this mount has at least one work child
                    if(parentRow->managedScroll)
                        host.value=first && p->kind==CANVAS251?VIEW_MANAGED_CANVAS251:VIEW_MANAGED251;
                    else if(first && (p->kind==LIST251 || p->kind==MULTILINE251))
                        host.value=VIEW_CONTENT251;
                    else if(parentRow->layout.value==VIEW_FIXED251)
                        host.value=first && p->kind==CANVAS251?VIEW_FILL_CANVAS251:VIEW_AUTO251;
                    else if(first && p->kind==CANVAS251 &&
                            parentRow->policies[0]==VclPolicyType::NEVER &&
                            parentRow->policies[1]==VclPolicyType::NEVER) {
                        // A named preview also owns Weld adjustment and
                        // policy operations. Keep the native axes for those
                        // calls and attach the canvas to the full viewport.
                        host.value=VIEW_MANAGED_CANVAS251;
                    } else host.value=parentRow->layout.value;
                }
            }
            if(p->kind==VIEW251 && p->managedScroll) {
                p->layout.value=VIEW_MANAGED251;
                p->packPolicies251();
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
            if(p->kind==TOOLS251 && p->commands) {
                if(!p->commands->pack()) return reject251("commands",p);
                p->commandsDirty=false;
                p->layout.commands=p->commands->wire.data();
                p->length=p->commands->wire.size();
            }
            p->ops.width=p->layout.width;p->ops.height=p->layout.height;
            if(p->layout.frame==1 && p->frameTitle) p->layout.frame=3;
            // A connected click handler must be allowed to reject an
            // input or change directories without tearing the dialog down.
            if(p->kind==ACTION251)
                p->layout.value=!wizard && p->click?ACTION_CLICK251:
                    !p->click && p->response==RET_HELP?ACTION_HELP251:ACTION_CLOSE251;
            setTip251(*p);
            p->layout.ops=&p->ops;
            layout.push_back(p->layout);
            if(p->kind==CANVAS251) {
                if(!p->surface->draw || !p->surface->prepare(p->layout)) return reject251("drawing area",p);
                items.push_back({p->kind,p->enabled,0,0,reinterpret_cast<const char*>(&p->surface->callbacks),0});
                continue;
            }
            if(p->type==u"GtkImage") {
                if(!p->prepareImage251()) return reject251("image",p);
            } else if(p->surface && !p->ops.icon && !(p->kind==PAGE251 && p->layout.hidden)) {
                if(!p->surface->prepare(layout251{})) return reject251("icon",p);
                p->ops.icon=&p->surface->callbacks;
            }
            if(p->kind==LINK251 && !p->select) return reject251("link",p);
            if(p->kind==COMBO251 || p->kind==LIST251) {
                items.emplace_back();
                if(!packOptions(*p,items.back())) return reject251("options",p);
                if(p->kind==COMBO251) p->dirtyText=false;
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
            p->dirtyText=false;
        }
        if(inlinePanel) {
            if(layout.empty() || fields!=int(items.size())) return reject251("panel content");
            window.ops=nullptr;
            window.modal=0;
            cancel=INLINE_PANEL251;
            layout.front().window=&window;
        } else if(!popup && !embedded) {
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
        // An editor callback may dispose its builder. Keep the row storage
        // alive until callback unwinding even after the Xt shell detaches.
        auto& form=*static_cast<FormModel251*>(ptr);
        auto keep=form.inlinePanel?form.inlineOwner.lock():std::shared_ptr<FormModel251>();
        if(form.inlinePanel && !keep) return 0;
        try {return changeImpl(ptr,index,value,active);}
        catch(...) {std::fprintf(stderr,"weld251 failed native change callback\n");return 0;}
    }
    static int changeImpl(void* ptr,int index,const char* value,int active){
        auto& s=*static_cast<FormModel251*>(ptr);
        if(index==LIST_SEARCH_ROW251) {
            if(active<0 || active>=s.fields || !value) return 0;
            return s.findPrefix251(*s.rows[active],*reinterpret_cast<const listkey251*>(value));
        }
        if(index==LIST_CURSOR_ROW251) {
            if(active<0 || active>=s.fields || s.rows[active]->kind!=LIST251) return 0;
            auto& p=*s.rows[active];
            if(value) {
                int i=*reinterpret_cast<const int*>(value);
                if(i<0 || i>=s.items[active].length || p.optionsChanged) return 0;
                p.itemCursor=p.tree?p.tree->visible[i]:i;
                return 1;
            }
            // Return a one-based Motif position. Zero means no explicit cursor.
            if(p.itemCursor<0 || size_t(p.itemCursor)>=p.options.size()) return 0;
            return 1+(p.tree?p.tree->screen(p.itemCursor):p.itemCursor);
        }
        if(index==COMBO_POPUP_ROW251) {
            if(active<0 || active>=s.fields || s.rows[active]->kind!=COMBO251) return 0;
            auto keep=s.owner;
            auto& origin=s.rowModel(active);
            auto* row=s.rows[active];
            bool delivered=false;
            auto peers=origin.peers;
            for(auto* peer:peers) {
                if(std::find(origin.peers.begin(),origin.peers.end(),peer)==origin.peers.end() ||
                   peer->part251()!=row) continue;
                if(peer->comboPopup251()) delivered=true;
                if(!s.running) return -1;
                if(s.panelsChanged || origin.panelsChanged) return REMOUNT251;
            }
            return delivered?s.packChanges251(1):INPUT_IDLE251;
        }
        if(index==COMMAND_ROW251 && active>=0 && active<s.fields)
            return s.packCommands251(active);
        if(index==HELP_ROW251) {
            auto keep=s.owner;
            s.help(active);
            if(!s.running) return -1;
            return s.panelsChanged?REMOUNT251:s.packChanges251(1);
        }
        if(index==REMEMBER_LIST251 && active>=0 && size_t(active)<s.rows.size() && value) {
            auto& p=*s.rows[active];
            if(p.kind!=LIST251) return 0;
            // A new model or a controller's explicit scroll request wins.
            if(!p.optionsChanged && p.layout.value==s.layout[active].value)
                p.layout.value=*reinterpret_cast<const int*>(value);
            return 1;
        }
        if(index==REMEMBER_FIELD251 && active>=0 && size_t(active)<s.rows.size()) {
            auto& p=*s.rows[active];
            if(p.kind!=FIELD251 && p.kind!=MULTILINE251 && p.kind!=SPIN251 && p.kind!=COMBO251)
                return 0;
            if(!p.edit) {
                p.edit=std::make_unique<edit251>();
                p.ops.edit=p.edit.get();
                p.edit->columns=p.kind==SPIN251?16:36;
                p.edit->editable=!(p.kind==MULTILINE251 && p.active);
                p.edit->limit=p.length;
            }
            p.select=false;
            return 1;
        }
        if(index==INPUT_ROW251 && value)
            return s.inputEvent251(*reinterpret_cast<const input251*>(value));
        if(index<0 || size_t(index)>=s.rows.size()) return 0;
        if(index>=s.fields && (s.rows[index]->kind!=ACTION251 || !s.rows[index]->click)) return 0;
        auto& p=*s.rows[index];
        auto& origin=s.rowModel(index);
        if(p.kind==RADIO251 && p.type==u"WizardStep") {
            // Xt has already toggled the indicator. Only the controller can
            // commit a transition, including when a page vetoes leaving.
            if(!s.wizard || !s.roadmap) return 0;
            if(active && p.enabled && !p.active && !s.panelsChanged) {
                auto keep=s.owner;
                auto id=p.id;
                auto peers=s.peers;
                for(auto* peer:peers) {
                    if(std::find(s.peers.begin(),s.peers.end(),peer)==s.peers.end() ||
                       peer->part251()!=s.wizard) continue;
                    bool accepted=peer->jumpPage251(id);
                    if(!s.running || (!s.owner && s.answerOverride>=0)) return -1;
                    if(accepted || s.panelsChanged) break;
                }
            }
            return s.panelsChanged?REMOUNT251:s.packChanges251(1);
        }
        const int oldPage=p.kind==BOOK251?p.layout.value:-1;
        auto* editEvent=p.kind==LIST251 && active==-3?reinterpret_cast<const celledit251*>(value):nullptr;
        if((p.kind==FIELD251 || p.kind==SPIN251 || (p.kind==COMBO251 && p.edit)) && active==ENTRY_INSERT251) {
            // Never dispatch changed or rewrite the field during XmNmodifyVerify.
            // Motif sends the normal valueChanged callback after acceptance.
            if(!value) return 0;
            const auto& edit=*reinterpret_cast<const insert251*>(value);
            auto keep=s.owner;
            auto input=OString(edit.bytes,edit.length);
            OUString text=OStringToOUString(input,osl_getThreadTextEncoding());
            if(OUStringToOString(text,osl_getThreadTextEncoding())!=input) return 0;
            auto peers=origin.peers;
            for(auto* peer:peers) {
                if(std::find(origin.peers.begin(),origin.peers.end(),peer)==origin.peers.end() ||
                   peer->part251()!=&p || !peer->filtersEntry251()) continue;
                if(!peer->filterEntry251(text) || !s.running || text.isEmpty()) return 0;
            }
            OString out;
            if(!encode(text,out)) return 0;
            if(out!=input) edit.replace(edit.context,out.getStr(),out.getLength());
            return 1;
        }
        const bool activation=(p.kind==FIELD251 || p.kind==SPIN251 || (p.kind==COMBO251 && p.edit)) &&
                              !value && active==ENTRY_ACTIVATE251;
        bool handled=false;
        if(editEvent || activation) { /* dispatched to the owning peer below */ }
        else if((p.kind==VIEW251 && value && (*value=='V' || *value=='H')) ||
                (p.kind==MULTILINE251 && !value)) {
            p.scrollingAxis=!value || *value=='V';
            if(p.adjustments) p.adjustments[p.scrollingAxis].value=active;
        }
        else if(p.kind==TOOLS251) {
            if(!p.commands->choose(active)) return 1;
            origin.commandsChanged251(p);
        }
        else if(p.kind==LINK251 || p.kind==PUSH251 || p.kind==MENU251 || p.kind==ACTION251) { /* handler below */ }
        else if(p.kind==LIST251 && value && *value=='H') {
            if(!p.columns || active<0 || active>=p.layout.ncols) return 0;
            p.columns->clicked=active;
        }
        else if(p.kind==LIST251) {
            const bool pointer=value && (*value=='P' || *value=='S');
            const bool activate=pointer && *value=='S';
            const bool hover=value && *value=='M';
            if(p.tree) {
                if(active<0 || active>=int(p.tree->visible.size())) return 1;
                if(value && *value=='T') {
                    int col=reinterpret_cast<const celltoggle251*>(value)->column;
                    if(col<0 || col>=p.layout.ncols) return 0;
                    p.tree->action=3;
                    p.tree->focusToggle=col;
                } else {
                    // Action 6 is selection only. A single click may
                    // toggle a radio/check row, but hovering never does.
                    p.tree->action=pointer && p.tree->clicks==1 ? 0 :
                        activate ? 5 : (pointer || hover || !value) ? 6 : value[0]-'0';
                    p.tree->focusToggle=-1;
                }
                active=p.tree->visible[active];
                if(active>=p.tree->size() || p.tree->nodes[active].disabled) return 1;
            }
            if(active<0 || active>=int(p.options.size())) return 1;
            p.active=activate || (value && !hover && !pointer) ||
                     (pointer && p.tree && p.tree->clicks==1);
            p.eventRow=active;
            if(p.selection) {
                if(!value || ((p.layout.count&LIST_ICONS251) && *value=='5'))
                    p.selection->receive(p.tree.get());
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
            bool complete=c.completion && p.operate(LASTINSERT251);
            p.text=text;p.edit->positioned=0;p.dirtyText=false;
            p.choice=entryMatch251(p.options,text,complete,c.matchCase,[&p](int i) {
                return p.edit->limit<=0 || p.options[i].m_sItem.getLength()<=p.edit->limit;
            });
            if(complete && p.choice>=0 && p.options[p.choice].m_sItem!=text) {
                p.text=p.options[p.choice].m_sItem;
                p.edit->anchor=text.getLength();
                p.edit->cursor=p.text.getLength();p.edit->positioned=1;p.dirtyText=true;
            }
            if(!comboEntry251(p,p.text,p.choice)) return 0;
            if(p.edit->positioned) {
                p.edit->anchor=c.toDisplay(p.edit->anchor);
                p.edit->cursor=c.toDisplay(p.edit->cursor);
            }
            c.wire.entry=c.current.getStr();
        }
        else if(p.kind==COMBO251) {
            p.typing=false;
            if(p.edit) p.edit->positioned=0;
            if(active<0 || active>=int(p.options.size())) return 1;
            p.choice=active;p.dirtyState=true;p.optionsChanged=true;
            p.text=p.options[active].m_sItem;
            p.dirtyText=bool(p.edit);
            p.combo->remember(p.text);
        }
        else if(p.kind==BOOK251) {
            if(active<0 || active>=int(p.pages.size())) return 0;
            p.requested=active;
        }
        else if(p.kind==EXPAND251) {p.active=active;p.dirtyState=true;}
        else if(p.kind==CALENDAR251) {
            Date d=p.date();
            if(active==CAL_PREV251 || active==CAL_NEXT251) {
                if((active==CAL_PREV251 && d.GetYear()==1 && d.GetMonth()==1) ||
                   (active==CAL_NEXT251 && d.GetYear()==9999 && d.GetMonth()==12)) return 1;
                d.SetDay(1);d.AddMonths(active==CAL_PREV251?-1:1);
                d.SetDay(std::min(p.calendarState251().day,int(d.GetDaysInMonth())));
            } else if(active==CAL_HOME251 || active==CAL_END251) {
                d.SetDay(active==CAL_HOME251?1:d.GetDaysInMonth());
            } else if(active>=CAL_LEFT251 && active<=CAL_DOWN251) {
                d.AddDays(active==CAL_LEFT251?-1:active==CAL_RIGHT251?1:active==CAL_UP251?-7:7);
                if(d.GetYear()<1 || d.GetYear()>9999) return 1;
            } else {
                int day=active%CAL_ACCEPT251-p.calendarState251().offset;
                if(day<1 || day>p.calendarState251().count) return 1;
                d.SetDay(day);
            }
            p.setDate(d);p.active=active>CAL_ACCEPT251;p.dirtyState=true;
        }
        else if(p.mask && value && (p.kind==FIELD251 || p.kind==SPIN251)) {
            if(!p.acceptMask251(value)) return 0;
            if(p.edit) p.edit->positioned=0;
            if(p.kind==SPIN251) {p.typing=true;p.direction=active;}
        }
        else if(p.kind==SPIN251) {
            p.typing=value!=nullptr;p.direction=active;
            if(value) {
                p.text=OStringToOUString(OString(value),osl_getThreadTextEncoding());
                if(p.edit) p.edit->positioned=0;
            }
        }
        else if(p.ranged()) {
            p.rangeState251().value=active;
            p.rangeState251().reason=value && *value?*value-'0':0;
        }
        else if((p.kind==FIELD251 || p.kind==MULTILINE251) && value) {
            p.text=OStringToOUString(OString(value),osl_getThreadTextEncoding());
            if(p.edit) p.edit->positioned=0;
        } else if(p.kind==TOGGLE251 || p.kind==CHECK251 || p.kind==RADIO251)
            origin.activate(p,p.kind==RADIO251 || active);
        else return 0;
        auto keep=s.owner;
        auto& current=origin.peers;
        if((p.kind==PUSH251 || p.kind==ACTION251) && p.click) {
            auto click=p.click;
            click();
            if(!s.running || (!s.owner && s.answerOverride>=0)) return -1;
        }
        // Keep the origin alive through re-entrant selection handlers.
        // Restore the previous event cause if a handler runs a nested loop.
        struct HoverScope {
            Part251& row;
            bool previous;
            ~HoverScope() {row.hoverChange=previous;}
        } hoverScope{p,p.hoverChange};
        p.hoverChange=p.kind==LIST251 && value && !editEvent && *value=='M';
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
        if(p.kind==VIEW251 || p.kind==MULTILINE251) p.scrollingAxis=-1;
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
        return s.packChanges251(activation && !handled?ENTRY_DEFAULT251:1);
    }
    int inputEvent251(const input251& event) {
        if(!running || event.row < -1 || (event.row>=0 && size_t(event.row)>=rows.size())) return 0;
        auto keep=owner;
        auto& origin=event.row<0?*this:rowModel(event.row);
        auto* row=event.row<0?find(dialogId):rows[event.row];
        if(!row) return 0;
        const bool bubble=event.kind==PRESSKEY251 || event.kind==RELEASEKEY251;
        bool delivered=false,consumed=false;
        auto deliver=[&](FormModel251& model,Part251* target) {
            if(!target || !(target->ops.inputFlags&event.kind)) return;
            auto current=model.peers;
            for(auto* peer:current) {
                if(std::find(model.peers.begin(),model.peers.end(),peer)==model.peers.end() ||
                   peer->part251()!=target || !(peer->subscriptions251()&event.kind)) continue;
                delivered=true;
                consumed=peer->dispatchInput251(event);
                if(!running || consumed || panelsChanged) return;
            }
        };
        for(auto* p=row;p;p=p->logicalParent) {
            deliver(origin,p);
            if(!running || consumed || !bubble || panelsChanged) break;
        }
        if(bubble && &origin!=this && running && !consumed && !panelsChanged)
            deliver(*this,find(dialogId));
        if(!running) return -1;
        if(panelsChanged || origin.panelsChanged) return REMOUNT251;
        if(!delivered) return INPUT_IDLE251;
        return packChanges251(consumed?INPUT_CONSUMED251:1);
    }
    bool packOptionChange251(int i) {
        auto& row=*rows[i];
        if(row.optionsChanged) {
            if(listSearch && listSearch->row==&row) listSearch.reset();
            if(!packOptions(row,items[i])) return 0;
        } else items[i].checked=row.tree?row.tree->screen(row.choice):row.choice;
        if(row.kind==COMBO251 && row.dirtyText) {
            items[i].select_all|=COMBO_TEXT251;
            row.dirtyText=false;
        }
        layout[i].columns=row.layout.columns;layout[i].ncols=row.layout.ncols;
        layout[i].hits=row.layout.hits;
        layout[i].selection=row.syncSelection251();
        return true;
    }
    int packCommands251(int i) {
        auto& row=*rows[i];
        if(row.kind==LIST251 || row.kind==COMBO251) {
            if(!row.optionsChanged) return INPUT_IDLE251;
            return packOptionChange251(i)?1:0;
        }
        if(!row.commandsDirty) return INPUT_IDLE251;
        if(!row.commands || !row.commands->pack()) return 0;
        if(row.commands->wire.size()!=size_t(items[i].length)) return REMOUNT251;
        layout[i].commands=row.layout.commands=row.commands->wire.data();
        items[i].select_all=1;
        row.commandsDirty=false;
        return 1;
    }
    int packChanges251(int resultCode) {
        auto& s=*this;
        for(size_t i=0;i<s.rows.size();i++) {
            auto& row=*s.rows[i];
            s.items[i].enabled=row.enabled;
            if(row.commandsDirty) {
                int status=packCommands251(i);
                if(status!=1) return status;
            }
            auto* windowState=s.layout[i].window;
            int mountedPolicy=s.layout[i].value;
            s.layout[i]=row.layout;
            if(row.kind==VIEW251)
                s.layout[i].value=mountedPolicy;
            s.layout[i].window=windowState;
            if(row.kind==COMBO251 || row.kind==LIST251) {
                if(!packOptionChange251(i)) return 0;
                continue;
            }
            if(row.ranged()) {if(!row.validRange()) return 0; continue;}
            s.items[i].checked=row.kind==METER251?int(std::clamp(row.percent,0.0,100.0)):row.mixed?2:int(row.active);
            if(row.dirtyText && row.kind!=MULTILINE251) {
                if(!displayText251(row,row.text,row.bytes)) return 0;
                s.items[i].text=row.bytes.getStr();
                row.dirtyText=false;
            }
        }
        return resultCode;
    }
    unsigned long popupAnchor251(weld::Widget* target,const OUString& id) {
        unsigned long window;
        if(auto* peer=dynamic_cast<Peer251*>(target)) {
            int args[3]={-1};
            if(!peer->part251()->operate(ANCHOR251,args)) fail251(file,id,"popup anchor");
            window=static_cast<unsigned int>(args[0]);
        } else window=handle();
        if(!window) fail251(file,id,"popup window");
        return window;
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
        if(index==DISMISS251) return RET_CANCEL;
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
    void help(int index=-1) {
        Widget* source=nullptr;
        OUString id;
        auto* top=find(dialogId);
        if(index>=0 && index<fields) {
            auto& origin=rowModel(index);
            for(auto* p=rows[index];p;p=p->logicalParent) {
                if(id.isEmpty() && !p->id.isEmpty()) id=p->help;
                for(auto* peer:origin.peers)
                    if(peer->part251()==p && (source=dynamic_cast<Widget*>(peer))) break;
                if(source) break;
            }
        }
        if(id.isEmpty() && top) id=top->help;
        if(id.isEmpty() && file==u"<direct>") id=parts.front().help;
        if(id.isEmpty() && file.lastIndexOf('.')>=0)
            id=file.copy(0,file.lastIndexOf('.'))+"/"+dialogId;
        for(auto* peer:peers) if(peer->part251()==top && dynamic_cast<Window*>(peer)) {
            if(!peer->allowHelp251(source)) return;
            break;
        }
        if(auto* h=Application::GetHelp()) h->Start(id,parent.get());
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
        static auto fn=plugin()?reinterpret_cast<Fn>(dlsym(plugin(),"sst251_form_v33")):nullptr;
        while(fn && prepare()){
            answerOverride=-1;
            running=true;
            if(trace()) std::fprintf(stderr,"owned251 sync %s fields=%d\n",OUStringToOString(file,RTL_TEXTENCODING_UTF8).getStr(),fields);
            int index=fn(handle(),caption.getStr(),items.data(),fields,items.size(),def,cancel,change,this,layout.data());
            if(index==REMOUNT251) {running=false;continue;}
            if(index>=0 || index==DISMISS251 || index==RESPONDED251) exposeParent251();
            if(index==RESPONDED251 || index==DISMISS251) {
                running=false;
                return index==RESPONDED251?answerOverride:RET_CANCEL;
            }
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
        popupWindow=0;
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
                s.popupWindow=0;
                std::fprintf(stderr,"weld251 failed to rebuild native layout\n");
                cb(RET_CANCEL);
            }
            return;
        }
        if(index==DISMISS251) {s.complete(RET_CANCEL);return;}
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
    using BeginForm251=drop251(*)(unsigned long,const char*,item251*,int,int,int,int,change251,void*,finish251,layout251*);
    static BeginForm251 beginForm251() {
        static auto fn=plugin()?reinterpret_cast<BeginForm251>(dlsym(plugin(),"sst251_begin_form_v33")):nullptr;
        return fn;
    }
    bool begin(std::shared_ptr<void> keep,const std::function<void(sal_Int32)>& cb){
        auto fn=beginForm251();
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
        for(auto& item:form.parts) item.ops.inputFlags&=~INITIAL251;
        row.ops.inputFlags|=INITIAL251;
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
#include "embedded-panel251.hxx"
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
    if(child.detached) return nullptr;
    if(child.logicalParent && !(form->popup && form->pageHost &&
                                child.logicalParent==form->find(form->dialogId)))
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
std::unique_ptr<Builder> buildPage251(Peer251& container,const OUString& root,const OUString& file) {
    auto outer=container.containerModel251();
    auto& page=*container.part251();
    if(!outer) fail251(file,page.id,"non-container parent");
    const bool fixed=page.kind==PAGE251 || page.type==u"WizardPage";
    if(!fixed || page.content.expired()) {
        MotifTree251 tree(root,file);
        auto inner=std::make_shared<FormModel251>();
        inner->root=root;inner->file=file;inner->parent=outer->parent;
        if(!tree.nodes.empty()) {
            const auto& type=tree.nodes.front().type;
            const bool row=type==u"GtkEntry" || type==u"GtkLabel" ||
                type==u"GtkComboBoxText" || type==u"GtkToggleButton" || type==u"GtkToolbar";
            inner->embedded=row || type==u"GtkBox" || type==u"GtkGrid" ||
                type==u"GtkFrame" || type==u"GtkScrolledWindow" ||
                type==u"GtkNotebook" || type==u"GtkPaned";
            inner->fragment=inner->embedded && !fixed && (row ||
                page.type==u"GtkGrid" || !outer->children251(page).empty());
        }
        if((inner->embedded || !fixed) && inner->parse(tree)) {
            if(inner->embedded) {
                if(!fixed) {
                    outer->materialize251(page);
                    if(page.kind!=GRID251 && page.kind!=GROUPBOX251)
                        fail251(file,page.id,"invalid embedded host");
                }
                inner->pageOwner=outer;inner->pageHost=&page;
                if(inner->fragment) outer->attachFragment251(page,inner);
                else page.content=inner;
                outer->layoutChanged251();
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
        if(file==u"modules/scalc/ui/posbox.ui") {
            auto& top=model->parts.front();
            auto* combo=model->find(u"pos_window"_ustr);
            if(!combo || !combo->edit) fail251(file,top.id,"position box entry");
            top.kind=GROUPBOX251;top.layout.vertical=1;
            combo->parent=&top;combo->ops.canFocus=1;combo->layout.value=1;
            combo->layout.grow=GROW_X251|GROW_Y251;
            attachPanel251(model);
        }
        return std::make_unique<OwnedBuilder251>(model);
    }
    MotifTree251 tree(root,file);
    if(interim && !tree.nodes.empty()) {
        const auto& type=tree.nodes.front().type;
        if(type==u"GtkBox" || type==u"GtkGrid" || type==u"GtkFrame" ||
           type==u"GtkPaned" || type==u"GtkScrolledWindow" || type==u"GtkNotebook") {
            if(!parent) return {};
            model->embedded=true;
            model->interimHost=file==u"svt/ui/scrollbars.ui" || file==u"svt/ui/tabbuttons.ui" ||
                file==u"svt/ui/tabbuttonsmirrored.ui" || file==u"modules/scalc/ui/inputbar.ui";
        }
    }
    if(!model->parse(tree)) {
        if(FormModel251::trace()) std::fprintf(stderr,"owned251 unsupported %s\n",OUStringToOString(file,RTL_TEXTENCODING_UTF8).getStr());
        return {};
    }
    model->root=root; model->file=file; model->parent=parent;
    if(interim && model->embedded && !model->interimHost) attachPanel251(model);
    return std::make_unique<OwnedBuilder251>(model);
}
}
}
