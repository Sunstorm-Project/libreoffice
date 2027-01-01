#include <vcl/menu.hxx>
#include <vcl/timer.hxx>
#include <menuitemlist.hxx>
#include <memory>
#include <string_view>
#include <iterator>
#include <osl/thread.h>
#include <rtl/ustrbuf.hxx>
#include <vcl/keycod.hxx>
#include <vcl/mnemonic.hxx>
#include <vector>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <com/sun/star/uno/Sequence.hxx>
#include <comphelper/dispatchcommand.hxx>
#include <com/sun/star/beans/PropertyValue.hpp>
#include <com/sun/star/frame/XDispatchResultListener.hpp>
#include <com/sun/star/frame/XLayoutManager.hpp>
#include <com/sun/star/text/XTextViewCursorSupplier.hpp>
#include <com/sun/star/text/XTextRange.hpp>
#include <com/sun/star/container/XIndexAccess.hpp>
#include <com/sun/star/uno/Exception.hpp>
#include "toolbar251.hxx"
#include "extra-tools251.hxx"
using BarChanges251=std::vector<std::pair<OUString,bool>>;
#include "toolbar-source251.hxx"
extern "C" {
__attribute__((visibility("hidden")))
int native_cde_icon251(unsigned long,unsigned);
void* native_create(unsigned,void**,void**);
int native_place(void*,unsigned long,int,int,unsigned,void*,void*);
__attribute__((visibility("hidden")))
void* native_tools251(void*,void*);
__attribute__((visibility("hidden")))
int native_palette251(void*,const char*,const char**);
__attribute__((visibility("hidden")))
unsigned long native_tool_anchor251(void*,int*,int*);
void* native_tool(void*,const char*,int,int,const char*,int);
__attribute__((visibility("hidden")))
void* native_extra_tool251(void*,const char*,int,const unsigned char*,const char*,int);
__attribute__((visibility("hidden")))
void* native_named_tool251(void*,const char*,int,const char*,int);
__attribute__((visibility("hidden")))
void native_rebind_find251(void*,void*,unsigned long);
__attribute__((visibility("hidden")))
int native_focus_find251(void*,const char*);
void native_tool_state251(void*,int,int);
__attribute__((visibility("hidden")))
void native_field_state251(void*,int,const char*);
__attribute__((visibility("hidden")))
void* native_split251(void*,const char*);
void native_destroy(void*);
void *native_strip(void**);
int native_dock(void*,void*,unsigned long,int,int,int,int);
void native_add(void*,const char*,int,int,int,int,unsigned,const char*,void*);
int native_register();
int native_context251(unsigned long,int,int,void*,void(*)(void*,void*));
}
// SalXLib can sleep indefinitely in select() on an idle X connection.
// Wake it once after Motif's mapping delay. Xt retains the actual timer,
// cancellation and widget lifetime. No widget pointer crosses this call.
// Hover help and cascades have independent deadlines. Restarting the
// hover timeout must never postpone a pending Motif cascade.
static Timer *helpWake251;
extern "C" __attribute__((visibility("hidden")))
void native_help_wake251(unsigned delay) {
    if(!delay) {delete helpWake251;helpWake251=nullptr;return;}
    if(!helpWake251) helpWake251=new Timer("Motif toolbar help");
    helpWake251->SetTimeout(delay);
    helpWake251->Start();
}
static Timer *cascadeWake251;
extern "C" __attribute__((visibility("hidden")))
void native_cascade_wake251(unsigned delay)
{
    if (!delay) {
        delete cascadeWake251;
        cascadeWake251=nullptr;
        return;
    }
    if (!cascadeWake251)
        cascadeWake251=new Timer("Motif cascade wake");
    cascadeWake251->SetTimeout(delay);
    cascadeWake251->Start();
}

namespace {
// Xt retains a stable callback address until each gadget is destroyed.
// The builder owns one reference while adding rows, including reentrant
// destruction. A callback copies the menu handles before dispatch.
struct MenuAction251 {
    VclPtr<Menu> root,owner;
    sal_uInt16 id;
};
struct MenuBlock251;
struct Binding {
    MenuBlock251* block;
    sal_uInt16 id;
    MenuAction251 action() const;
};
struct MenuBlock251 {
    VclPtr<Menu> root,owner;
    unsigned refs=1,used=0;
    Binding slots[8];
    MenuBlock251(Menu* top,Menu* parent):root(top),owner(parent) {}
    void release() { if(!--refs) delete this; }
};
MenuAction251 Binding::action() const {return {block->root,block->owner,id};}
struct MenuRows251 {
    struct Release {void operator()(MenuBlock251* p) const {p->release();}};
    std::unique_ptr<MenuBlock251,Release> current;
    Binding* append(Menu* top,Menu* parent,sal_uInt16 id) {
        if(!current || current->used==std::size(current->slots))
            current.reset(new MenuBlock251(top,parent));
        auto& row=current->slots[current->used++];
        row={current.get(),id};
        ++current->refs;
        return &row;
    }
};
struct Panel { void* key; void* shell; MenuBar* root; unsigned long parent; void *menu,*tools; int width,height; void *strip,*box; int sx,sy,sw,sh,dockWidth; const Tool251* buttons; ToolbarSource251 source;
    EntryAction251 entry;
    BarChanges251 bars;
    std::vector<ToolState251> observed;
    std::unique_ptr<ToolbarSubscription251> listeners;
    void attach(ListenTools251 listen) {
        if(observed.empty() || (listeners && listeners->bound())) return;
        // A frame can be painted before its document view is attached.
        // Retry on the next panel paint, never poll the command dispatcher.
        listeners.reset();
        listeners=listen(key,observed,native_tool_state251);
    }
};
enum class Watch251 { None, Action, Toggle };
static Watch251 watchTool251(const char* command) {
    std::string_view url(command);
    if(!url.starts_with(".uno:")) return Watch251::None;
    url.remove_prefix(5);
    static constexpr std::string_view actions[]={
        "Save","Undo","Redo","Cut","Copy","Paste","ResetAttributes",
        "IncrementIndent","DecrementIndent","ParaspaceIncrease","ParaspaceDecrease",
        "BringToFront","SendToBack","Forward","Backward","ReverseOrder",
        "MirrorHorz","MirrorVert","SplitCell","MergeCells","TransformDialog"
    };
    static constexpr std::string_view toggles[]={
        "TrackChanges","ShowTrackedChanges","MailMergeExcludeEntry","DefaultBullet","DefaultNumbering",
        "Bold","Italic","Underline","Strikeout","SuperScript","SubScript",
        "ControlCodes","WrapText","ToggleMergeCells","FreezePanes","SplitWindow",
        "StartPara","EndPara","CenterPara","JustifyPara","AlignLeft","AlignRight",
        "AlignHorizontalCenter","AlignTop","AlignBottom","AlignVCenter","GridUse",
        "GridVisible","HelplinesMove","GlueEditMode","ToggleObjectBezierMode",
        "ParaLeftToRight","ParaRightToLeft","DefaultBullet","DefaultNumbering"
    };
    for(auto name:actions) if(name==url) return Watch251::Action;
    for(auto name:toggles) if(name==url) return Watch251::Toggle;
    return Watch251::None;
}
std::vector<Panel> panels;
using Visible251=bool(*)(const Menu*,sal_uInt16);
Visible251 visible251=nullptr;
struct Context251 {Menu* root;VclPtr<Menu>* selected;sal_uInt16 id;};
Context251 *context251=nullptr;
// Xt may call back into UNO while posting or populating a submenu. Never
// leave the address of a stack selection behind on an exceptional exit.
struct MenuContextScope251 {
    Visible251 saved=visible251;
    MenuContextScope251(Context251& state,Visible251 check) {
        visible251=check;
        context251=&state;
    }
    ~MenuContextScope251() {
        context251=nullptr;
        visible251=saved;
    }
};
// XmStringCreateLocalized consumes locale bytes. Transliterate display
// punctuation only when the active desktop encoding cannot represent it.
static OString menuText251(const OUString& text) {
    const auto encoding=osl_getThreadTextEncoding();
    auto bytes=OUStringToOString(text,encoding);
    if(encoding==RTL_TEXTENCODING_UTF8 || OStringToOUString(bytes,encoding)==text)
        return bytes;
    OUStringBuffer plain;
    for(sal_Int32 i=0;i<text.getLength();++i) {
        switch(text[i]) {
            case 0x2018:case 0x2019:case 0x201a:case 0x201b:plain.append(u'\'');break;
            case 0x201c:case 0x201d:case 0x201e:case 0x201f:plain.append(u'"');break;
            case 0x2026:plain.append(u"..."_ustr);break;
            case 0x2010:case 0x2011:case 0x2013:case 0x2014:case 0x2212:plain.append(u'-');break;
            case 0xa0:case 0x2009:case 0x202f:plain.append(u' ');break;
            case 0x200e:case 0x200f:break;
            default:plain.append(text[i]);break;
        }
    }
    return OUStringToOString(plain.makeStringAndClear(),encoding);
}
void populate(Menu *root, Menu *owner, void *pane) {
    MenuRows251 rows;
    const bool survey=std::getenv("SST251_CONTROL_TRACE")!=nullptr;
    const auto count=owner->GetItemCount();
    if(survey) std::fprintf(stderr,"control251 menu %p %p %d %u\n",
        static_cast<void*>(root),static_cast<void*>(owner),
        int(context251 && context251->root==root),unsigned(count));
    for(sal_uInt16 pos=0; pos<count; ++pos) {
        if(!visible251(owner,pos)) continue;
        // Read the same positional row that passed ImplIsVisible. Keep
        // only values across label conversion and native callbacks.
        const auto* item=owner->GetItemList()->GetDataFromPos(pos);
        const sal_uInt16 id=item ? item->nId : 0;
        if(!id) { if(owner!=root || (context251 && root==context251->root)) native_add(pane,nullptr,0,0,0,0,0,nullptr,nullptr); continue; }
        const auto bits=item->nBits;
        const bool checked=item->bChecked,enabled=item->bEnabled,cascade=item->pSubMenu.get()!=nullptr;
        if(survey) {
            // Dynamic rows can contain filenames. Keep only an occurrence
            // token, never command parameters, labels or document contents.
            unsigned token=2166136261u;
            const auto& command=item->aCommandStr;
            for(sal_Int32 j=0;j<command.getLength();++j)
                token=(token^unsigned(command[j]))*16777619u;
            std::fprintf(stderr,"control251 row %p %u %u %p %d %d %08x\n",
                static_cast<void*>(owner),unsigned(pos),unsigned(id),
                static_cast<void*>(item->pSubMenu.get()),int(enabled),int(checked),token);
        }
        auto accel=item->aAccelKey;
        auto raw=item->aText;
        unsigned mnemonic=0;
        for(sal_Int32 k=0;k+1<raw.getLength();++k) {
            if(raw[k]!='~') continue;
            auto c=raw[++k];
            if(c=='~') continue;
            if(c>32 && c<127) mnemonic=c;
            break;
        }
        auto text=MnemonicGenerator::EraseAllMnemonicChars(raw);
        int kind=(bits & MenuItemBits::RADIOCHECK)!=MenuItemBits::NONE ? 2 :
            ((bits & (MenuItemBits::CHECKABLE | MenuItemBits::AUTOCHECK))!=MenuItemBits::NONE || checked) ? 1 : 0;
        OString shortcut;
        if(!cascade && accel.GetCode()) shortcut=menuText251(accel.GetName());
        OString label=menuText251(text);
        native_add(pane,label.getStr(),cascade,enabled,
                   kind,checked,mnemonic,shortcut.getStr(),
                   enabled?rows.append(root,owner,id):nullptr);
    }
    if(survey) std::fprintf(stderr,"control251 end %p\n",static_cast<void*>(owner));
}
const Tool251 *moduleTools(MenuBar *bar) {
    const auto count=bar->GetItemCount();
    for(sal_uInt16 i=0;i<count;++i) {
        const auto* item=bar->GetItemList()->GetDataFromPos(i);
        if(!item || !item->nId) continue;
        const auto& cmd=item->aCommandStr;
        if(cmd==u".uno:SheetMenu" || cmd==u".uno:DataMenu") return scalcTools;
        if(cmd==u".uno:ShapeMenu" || cmd==u".uno:PageMenu") return sdrawTools;
    }
    return swriterTools;
}
}
extern "C" __attribute__((visibility("default")))
int sst251_context_v1(PopupMenu *root,unsigned long parent,int x,int y,Visible251 check,VclPtr<Menu>* selected) {
    if(!root || !parent || !check || !selected || context251 || !native_register()) return -1;
    Context251 state{root,selected,0};
    MenuContextScope251 scope(state,check);
    int rc=native_context251(parent,x,y,root,[](void* ptr,void* pane){
        auto* menu=static_cast<PopupMenu*>(ptr);
        populate(menu,menu,pane);
    });
    return rc<0?-1:state.id;
}
extern "C" void native_free(void *ptr) {static_cast<Binding*>(ptr)->block->release();}
extern "C" void native_activate(void *ptr) {
    auto item=static_cast<Binding*>(ptr)->action();
    if(item.root->isDisposed() || item.owner->isDisposed()) return;
    if(std::getenv("SST251_MENU_TRACE")) {
        auto count=item.owner->GetItemCount();
        for(sal_uInt16 i=0;i<count;++i) {
            const auto* row=item.owner->GetItemList()->GetDataFromPos(i);
            if(!row || row->nId!=item.id) continue;
            fprintf(stderr,"menu activation id=%u enabled=%d command=%s\n",
                    unsigned(item.id),int(row->bEnabled),menuText251(row->aCommandStr).getStr());
            break;
        }
    }
    if(context251 && item.root.get()==context251->root) {
        if(item.owner->IsItemEnabled(item.id)) {
            *context251->selected=item.owner;
            context251->id=item.id;
        }
        return;
    }
    if(item.owner->IsItemEnabled(item.id))
        item.root->HandleMenuCommandEvent(item.owner,item.id);
}
extern "C" void native_release_tools251(void *ptr) { delete static_cast<VclPtr<Menu>*>(ptr); }
#include "toolbar-choice251.inc"
extern "C" __attribute__((visibility("hidden")))
int native_entry251(void *ptr,const char* command,const char* text,unsigned flags) {
    auto root=*static_cast<VclPtr<Menu>*>(ptr);
    if(root->isDisposed()) return 0;
    try {
        for(const auto& panel:panels) {
            if(panel.root!=root.get()) continue;
            return panel.entry(panel.key,command,text,flags);
        }
    } catch(const css::uno::Exception&) {
        fprintf(stderr,"Motif entry dispatch failed for %s\n",command);
    }
    return 0;
}
namespace {
VclPtr<PopupMenu> toolbarMenu251(Menu* owner,const OUString& command) {
    if(!owner || owner->isDisposed()) return {};
    for(sal_uInt16 i=0;i<owner->GetItemCount();++i) {
        const auto* item=owner->GetItemList()->GetDataFromPos(i);
        if(item && item->aCommandStr==command && item->bEnabled && visible251(owner,i))
            return owner->GetPopupMenu(item->nId);
    }
    return {};
}
struct ToolbarMenuScope251 {
    VclPtr<Menu> root;
    VclPtr<PopupMenu> menu;
    ToolbarMenuScope251(Menu* bar,Menu* parent,const OUString& command)
        : root(bar),menu(toolbarMenu251(parent,command)) {
        if(menu && !menu->isDisposed()) root->HandleMenuActivateEvent(menu);
    }
    ~ToolbarMenuScope251() {
        if(menu && !menu->isDisposed() && !root->isDisposed()) root->HandleMenuDeActivateEvent(menu);
    }
};
bool recentDocuments251(const ToolbarTarget251& target,void* anchor) {
    if(context251 || !visible251) return false;
    int x=0,y=0;
    auto parent=native_tool_anchor251(anchor,&x,&y);
    if(!parent) return false;
    // Borrow the actual menu controller, including its disabled rows,
    // clear-list command, per-document trust checks and recent-file URLs.
    ToolbarMenuScope251 file(target.root,target.root,u".uno:PickList"_ustr);
    if(!target.current() || !file.menu || file.menu->isDisposed()) return false;
    ToolbarMenuScope251 recent(target.root,file.menu,u".uno:RecentFileList"_ustr);
    if(!target.current() || !recent.menu || recent.menu->isDisposed()) return false;
    VclPtr<Menu> selected;
    Context251 state{target.root,&selected,0};
    int result;
    {
        MenuContextScope251 scope(state,visible251);
        result=native_context251(parent,x,y,&recent,[](void* data,void* pane) {
            auto& current=*static_cast<ToolbarMenuScope251*>(data);
            populate(current.root,current.menu,pane);
        });
    }
    if(result<0) return false;
    if(!state.id) return true;
    if(!target.current() || !selected || selected->isDisposed() || !selected->IsItemEnabled(state.id))
        return false;
    target.root->HandleMenuCommandEvent(selected,state.id);
    return true;
}
}
extern "C" void native_command251(void *ptr,const char *command,void *anchor) {
    // Dispatch may destroy the shell and release the toolbar's owner.
    // Trace the attempt separately from any observed document change.
    if(std::getenv("SST251_MENU_TRACE"))
        fprintf(stderr,"toolbar activation command=%s\n",command);
    auto root=*static_cast<VclPtr<Menu>*>(ptr);
    if(root->isDisposed() || (context251 && root.get()==context251->root)) return;
    try {
        bool secondary=*command=='@';
        if(secondary) ++command;
        auto url=OUString::createFromAscii(command);
        const Tool251* tools=nullptr;
        for(const auto& panel:panels)
            if(panel.root==root.get()) { tools=panel.buttons; break; }
        if(!tools) return;
        ToolbarTarget251 target(root.get());
        if(!target.current()) {
            fprintf(stderr,"No owning document for toolbar %s\n",command);
            return;
        }
        if(url==u".uno:ExitSearch") {
            css::uno::Reference<css::beans::XPropertySet> properties(target.frame,css::uno::UNO_QUERY_THROW);
            css::uno::Reference<css::frame::XLayoutManager> manager;
            if(!(properties->getPropertyValue(u"LayoutManager"_ustr)>>=manager) || !manager.is() ||
               !target.current()) {
                fprintf(stderr,"Motif: cannot resolve Find toolbar owner\n");
                return;
            }
            auto component=target.frame->getComponentWindow();
            auto resource=u"private:resource/toolbar/findbar"_ustr;
            manager->hideElement(resource);
            manager->destroyElement(resource);
            if(component.is() && !target.root->isDisposed() && target.frame->getController()==target.controller)
                component->setFocus();
            return;
        }
        if(url==u".uno:CharmapControl") {
            if(!symbolChoice251(target,anchor))
                fprintf(stderr,"Motif: cannot insert special character\n");
            return;
        }
        if(url==u".uno:RecentFileList") {
            if(!recentDocuments251(target,anchor))
                fprintf(stderr,"Motif: cannot open recent documents for the current frame\n");
            return;
        }
        if(url==u".uno:GetUndoStrings" || url==u".uno:GetRedoStrings") {
            HistoryChoice251 list;
            if(!list.run(target,url==u".uno:GetUndoStrings"))
                fprintf(stderr,"Motif: history changed or unavailable for %s\n",command);
            return;
        }
        if(url==u".uno:AVMediaToolBox") {
            LineCatalog251 query{};
            query.kind=LineCatalog251::Kind::Media;
            if(!target.current(&query)) {
                fprintf(stderr,"Motif: no active media object for playback\n");
                return;
            }
            static const char controls[]="play\0Play\0pause\0Pause\0stop\0Stop\0"
                "|back\0Back 5 seconds\0forward\0Forward 5 seconds\0|loop\0Toggle Loop\0mute\0Toggle Mute\0";
            const char* action=nullptr;
            if(native_palette251(anchor,controls,&action)<0) {
                fprintf(stderr,"Motif: cannot post media controls\n");
                return;
            }
            if(!action) return;
            query.selected=OUString::createFromAscii(action);
            if(!target.current(&query)) {
                fprintf(stderr,"Motif: media selection changed\n");
                return;
            }
            css::uno::Sequence<css::beans::PropertyValue> args(1);
            args.getArray()[0].Name=u"AVMediaToolBox"_ustr;
            args.getArray()[0].Value=query.value;
            if(!target.dispatch(url,args)) fprintf(stderr,"Motif: media action failed\n");
            return;
        }
        // The Insert toolbar can open both the field menu and the table
        // picker. A leaf with the same URL as its parent executes directly.
        // Detect nontrivial cycles before posting another native menu.
        std::vector<char> saveOptions;
        const char* visited[8]={};
        for(unsigned depth=0;;++depth) {
            if(!depth && !secondary && (url==u".uno:Underline" || url==u".uno:DefaultBullet" ||
                                       url==u".uno:DefaultNumbering")) break;
            const char* records=palette251(tools,url);
            if(!records) break;
            if(depth==std::size(visited) ||
               std::find(visited,visited+depth,records)!=visited+depth) {
                fprintf(stderr,"Invalid nested toolbar menu %s\n",command);
                return;
            }
            visited[depth]=records;
            if(url==u".uno:SaveAsMenu") {
                for(auto* row=records;*row;) {
                    if(*row=='|') {saveOptions.push_back('|');++row;}
                    LineCatalog251 query{};
                    query.kind=LineCatalog251::Kind::Enabled;
                    query.selected=OUString::createFromAscii(row);
                    bool enabled=false;
                    if(!target.current(&query) || !(query.value>>=enabled)) {
                        fprintf(stderr,"Motif: missing Save As state for %s\n",row);
                        return;
                    }
                    if(!enabled) saveOptions.push_back('!');
                    const char* label=row+std::strlen(row)+1;
                    const char* end=label+std::strlen(label)+1;
                    saveOptions.insert(saveOptions.end(),row,end);
                    row=end;
                }
                saveOptions.push_back(0);
                records=saveOptions.data();
            }
            css::uno::Sequence<OUString> bullets;
            if(!std::strcmp(records,"@documentBullets")) {
                LineCatalog251 query{};
                query.kind=LineCatalog251::Kind::Bullets;
                if(!target.current(&query) || !(query.value>>=bullets) || !bullets.hasElements()) {
                    if(!target.current()) return;
                    records+=std::strlen(records)+1;
                    records+=std::strlen(records)+1;
                }
            }
            const char* selected=nullptr;
            if(native_palette251(anchor,records,&selected)<0) {
                fprintf(stderr,"Motif popup failed for toolbar %s\n",command);
                return;
            }
            if(!selected) return;
            if(!target.current()) {
                fprintf(stderr,"Toolbar target changed during selection %s\n",command);
                return;
            }
            if(std::getenv("SST251_MENU_TRACE"))
                fprintf(stderr,"toolbar selection parent=%s command=%s\n",command,selected);
            if(*selected=='@') {
                auto token=OUString::createFromAscii(selected);
                if(token==u"@documentBullets") {
                    if(!documentBullets251(target,bullets))
                        fprintf(stderr,"Motif: document bullet no longer available\n");
                    return;
                }
                bool list=token==u"@dashList" || token==u"@startList" || token==u"@endList";
                if(!(list?lineChoice251(target,token):preset251(target,url,token)))
                    fprintf(stderr,"Unavailable toolbar selection %s %s\n",command,selected);
                return;
            }
            if(url.equalsAscii(selected)) break;
            command=selected;
            url=OUString::createFromAscii(selected);
        }
        const char* colorTitle=documentColor251(url);
        const bool parameterized=colorTitle || url==u".uno:ClassificationApply" || url==u".uno:LineWidth" ||
                                 url==u".uno:StyleApply" || url==u".uno:CharFontName" ||
                                 url==u".uno:FontHeight";
        if(!(parameterized ? toolbarChoice251(target,url,colorTitle)
                           : target.dispatch(url,css::uno::Sequence<css::beans::PropertyValue>())))
            fprintf(stderr,"Unavailable toolbar command %s\n",command);
    } catch(const css::uno::Exception&) {
        fprintf(stderr,"Toolbar dispatch failed %s\n",command);
    }
}
extern "C" void native_fill(void *ptr,void *pane) {
    auto item=static_cast<Binding*>(ptr)->action();
    if(item.root->isDisposed() || item.owner->isDisposed()) return;
    VclPtr<PopupMenu> sub=item.owner->GetPopupMenu(item.id);
    if(!sub) return;
    item.root->HandleMenuActivateEvent(sub);
    if(sub->isDisposed() || item.root->isDisposed()) return;
    populate(item.root,sub,pane);
    item.root->HandleMenuDeActivateEvent(sub);
}
extern "C" __attribute__((visibility("default")))
int sst251_ui_v4(void *key,MenuBar *bar,unsigned long parent,int x,int y,int width,Visible251 check,ToolbarSource251 source,ListenTools251 listen,const BarChanges251& bars,EntryAction251 entry,bool focusFind) {
    if(!source || !listen || !entry) return 0;
    if(bar) { if(!check) return 0; visible251=check; }
    auto retire=[](auto it) {
        void *old=it->shell;
        void *strip=it->strip;
        it->listeners.reset();
        panels.erase(it);
        if(strip) native_destroy(strip);
        native_destroy(old);
    };
    auto focusSearch=[&]() {
        if(!focusFind) return;
        VclPtr<Menu> keep(bar);
        ToolbarTarget251 target(keep);
        if(!target.current()) return;
        OUString selection;
        try {
            css::uno::Reference<css::text::XTextViewCursorSupplier> writer(target.controller,css::uno::UNO_QUERY);
            if(writer.is()) {
                auto cursor=writer->getViewCursor();
                if(cursor.is()) selection=cursor->getString();
            } else {
                auto model=target.controller->getModel();
                if(model.is()) {
                    css::uno::Reference<css::container::XIndexAccess> ranges(
                        model->getCurrentSelection(),css::uno::UNO_QUERY);
                    if(ranges.is() && ranges->getCount()>0) {
                        css::uno::Reference<css::text::XTextRange> range(ranges->getByIndex(0),css::uno::UNO_QUERY);
                        if(range.is()) selection=range->getString();
                    }
                }
            }
        } catch(const css::uno::Exception&) {
            fprintf(stderr,"Motif: cannot read Find selection\n");
        }
        if(!target.current()) return;
        auto bytes=OUStringToOString(selection,osl_getThreadTextEncoding());
        if(bytes.getLength()>65535 || bytes.indexOf('\0')>=0 ||
           OStringToOUString(bytes,osl_getThreadTextEncoding())!=selection) {
            fprintf(stderr,"Motif: selection cannot be represented in Find field\n");
            bytes.clear();
        }
        for(auto& panel:panels) if(panel.key==key && panel.shell==target.shell) {
            if(!native_focus_find251(panel.tools,bytes.getStr()))
                fprintf(stderr,"Motif: Find field is not available\n");
            break;
        }
    };
    bool replacing=false;
    for(auto it=panels.begin();it!=panels.end();++it) {
        if(it->key!=key) continue;
        if(bar && bar==it->root && parent==it->parent && width>0 && it->bars==bars) {
            it->attach(listen);
            if(width!=it->width) {
                it->width=width;
                it->height=native_place(it->shell,parent,x,y,width,it->menu,it->tools);
            }
            int height=it->height;
            focusSearch();
            return height;
        }
        // Keep a live document's original panel until its replacement is ready.
        replacing=bar && bar==it->root && parent==it->parent && width>0;
        if(!replacing) retire(it);
        break;
    }
    if(!bar || !parent || width<1 || !bar->GetItemCount() || !native_register()) return 0;
    void *menu,*tools;
    auto shell=native_create(width,&menu,&tools);
    populate(bar,bar,menu);
    const auto *buttons=moduleTools(bar);
    if(!native_cde_icon251(parent,buttons==swriterTools ? 0 : buttons==scalcTools ? 1 : 2))
        fprintf(stderr,"CDE window icon installation failed for %lu\n",static_cast<unsigned long>(parent));
    void *strip=nullptr,*box=nullptr;
    const unsigned module=buttons==swriterTools ? 0 : buttons==scalcTools ? 1 : 2;
    auto visible=[&](std::u16string_view name) {
        for(const auto& change:bars)
            if(change.first==name) return change.second;
        return true;
    };
    bool standard=visible(u"standardbar");
    bool format=visible(module==0 ? u"textobjectbar" : module==1 ? u"formatobjectbar" : u"drawingobjectbar");
    bool drawing=module==2 && visible(u"toolbar");
    if(drawing) strip=native_strip(&box);
    auto *mainTools=native_tools251(tools,new VclPtr<Menu>(bar));
    auto *sideTools=box ? native_tools251(box,new VclPtr<Menu>(bar)) : nullptr;
    std::vector<ToolState251> observed;
    auto split=[&](void* host,const char* action) {
        std::string_view url(action);
        const char* menu=nullptr;
        if(url==".uno:Underline") menu="@.uno:Underline";
        else if(url==".uno:DefaultBullet") menu="@.uno:DefaultBullet";
        else if(url==".uno:DefaultNumbering") menu="@.uno:DefaultNumbering";
        else if(url==".uno:Save") menu=".uno:SaveAsMenu";
        else if(url==".uno:Undo") menu=".uno:GetUndoStrings";
        else if(url==".uno:Redo") menu=".uno:GetRedoStrings";
        else if(url==".uno:Open" || url==".uno:OpenFromWriter" || url==".uno:OpenFromCalc")
            menu=".uno:RecentFileList";
        else if(buttons==swriterTools && url==".uno:TrackChanges") menu=".uno:RecordTrackedChangesMenu";
        else if(buttons==swriterTools && url==".uno:ShowTrackedChanges") menu=".uno:ShowTrackedChangesMenu";
        if(!menu) return true;
        auto* arrow=native_split251(host,menu);
        if(!arrow) {fprintf(stderr,"Motif: cannot attach %s\n",menu);return false;}
        if(url==".uno:Save") observed.push_back({".uno:SaveAs",arrow});
        else if(watchTool251(action)!=Watch251::None) observed.push_back({action,arrow});
        return true;
    };
    unsigned n=0,section=0;
    bool ready=mainTools && (!box || sideTools);
    for(;ready && buttons[n].command;++n) {
        const auto &b=buttons[n];
        if(b.boundary==2) ++section;
        if(!(section==1 ? standard : module==2 && section==2 ? drawing : format)) continue;
        auto watch=watchTool251(b.command);
        const char* help=b.label;
        if(!std::strcmp(b.command,".uno:Bold")) help="Bold";
        else if(!std::strcmp(b.command,".uno:Italic")) help="Italic";
        else if(!std::strcmp(b.command,".uno:Underline")) help="Underline";
        else if(!std::strcmp(b.command,".uno:Color")) help="Text Color";
        else if(!std::strcmp(b.command,".uno:ControlCodes")) help="Formatting Marks";
        auto* host=box && section==2 ? sideTools : mainTools;
        auto* button=native_tool(host,help,b.boundary,b.icon,b.command,watch==Watch251::Toggle);
        ready=button && split(host,b.command);
        if(ready && watch!=Watch251::None) observed.push_back({b.command,button});
    }
    // Only resolve text and allocate pixmaps for additional bars requested
    // by the owning frame. The common path never touches the extra catalog.
    for(const auto& change:bars) {
        if(!ready || !change.second) continue;
        const ExtraBar251* group=nullptr;
        for(const auto& candidate:extraBars251) {
            if(candidate.module==module && change.first.equalsAscii(extraText251+candidate.name)) {
                group=&candidate;
                break;
            }
        }
        if(!group) {
            fprintf(stderr,"Motif: unknown toolbar %s\n",menuText251(change.first).getStr());
            ready=false;
            break;
        }
        for(unsigned i=0;ready && i<group->count;++i) {
            const auto& item=extraItems251[group->first+i];
            const char* command=extraText251+item.command;
            auto text=menuText251(OUString::fromUtf8(extraText251+item.label));
            auto watch=watchTool251(command);
            bool toggle=watch==Watch251::Toggle;
            void* button;
            if(item.icon>=0)
                button=native_extra_tool251(mainTools,text.getStr(),item.boundary,
                                            extraBits251[item.icon],command,toggle);
            else if(item.icon<=-2)
                button=native_tool(mainTools,text.getStr(),item.boundary,-2-item.icon,command,toggle);
            else
                button=native_named_tool251(mainTools,text.getStr(),item.boundary,command,toggle);
            ready=button!=nullptr;
            if(!ready) fprintf(stderr,"Motif: failed creating %s on %s\n",command,extraText251+group->name);
            std::string_view url(command);
            if(ready) ready=split(mainTools,command);
            if(ready && (url==".uno:AbsoluteRecord" || url==".uno:RecTotal" || url==".uno:MailMergeCurrentEntry" || url==".uno:ScalingFactor"))
                observed.push_back({command,button,native_field_state251});
            else if(ready && watch!=Watch251::None) observed.push_back({command,button});
        }
    }
    if(!ready) {
        fprintf(stderr,"Motif toolbar palette or icon upload failed at item %u\n",n);
        if(strip) native_destroy(strip);
        native_destroy(shell);
        return 0;
    }
    int height=native_place(shell,parent,x,y,width,menu,tools);
    if(height<=0) {
        if(strip) native_destroy(strip);
        native_destroy(shell);
        return 0;
    }
    if(replacing) {
        for(auto it=panels.begin();it!=panels.end();++it) {
            if(it->key!=key) continue;
            native_rebind_find251(it->tools,tools,parent);
            retire(it);
            break;
        }
    }
    panels.push_back({key,shell,bar,parent,menu,tools,width,height,strip,box,-1,-1,-1,-1,0,buttons,source,entry,bars,std::move(observed),{}});
    panels.back().attach(listen);
    fprintf(stderr,"Motif panel width=%d height=%d menus=%u tools=%u\n",width,height,bar->GetItemCount(),n);
    focusSearch();
    return height;
}
extern "C" int native_focus(void *,void *);
extern "C" __attribute__((visibility("hidden"))) void native_menu_stage251(char);
extern "C" int native_keyboard(unsigned long parent,void *key) {
    native_menu_stage251('K');
    if(std::getenv("SST251_MENU_TRACE"))
        fprintf(stderr,"menu lookup parent=%lu panels=%u\n",parent,unsigned(panels.size()));
    for(auto &p:panels)
        if(p.parent==parent) return native_focus(p.menu,key);
    return 0;
}

extern "C" __attribute__((visibility("default")))
int sst251_dock(void *key,int x,int y,int w,int h,int place) {
    for(auto &p:panels) {
        if(p.key!=key || !p.strip) continue;
        if(place && (x!=p.sx || y!=p.sy || w!=p.sw || h!=p.sh)) {
            p.sx=x; p.sy=y; p.sw=w; p.sh=h;
            p.dockWidth=native_dock(p.strip,p.box,p.parent,x,y,w,h);
            if(p.dockWidth<0) {
                native_destroy(p.strip);
                p.strip=nullptr;
                p.box=nullptr;
                p.dockWidth=0;
            }
        }
        return p.dockWidth;
    }
    return 0;
}
