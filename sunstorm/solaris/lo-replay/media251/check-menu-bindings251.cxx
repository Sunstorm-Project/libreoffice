// SPDX-License-Identifier: MPL-2.0
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <iomanip>
#include <memory>
#include <string>
#include <vector>
#include <set>
#include <algorithm>
#include <functional>
using sal_uInt16=unsigned short;
using sal_Int32=int;
struct OUString:std::u16string {
    using std::u16string::u16string;
    int getLength() const {return size();}
};
struct OString:std::string {
    const char* getStr() const {return c_str();}
};
struct MnemonicGenerator {static auto EraseAllMnemonicChars(OUString t){std::erase(t,u'~');return t;}};
OString menuText251(const OUString& t){OString s;s.assign(t.begin(),t.end());return s;}
enum class MenuItemBits {NONE=0,CHECKABLE=1,AUTOCHECK=2,RADIOCHECK=4};
auto operator&(MenuItemBits a,MenuItemBits b){return MenuItemBits(int(a)&int(b));}
auto operator|(MenuItemBits a,MenuItemBits b){return MenuItemBits(int(a)|int(b));}
int conversions,comparisons;
struct KeyCode {
    int code=0;
    int GetCode() const{return code;}
    OUString GetName() const{++conversions;return u"Ctrl+Z";}
};
struct Menu;
using MenuBar=Menu;
using PopupMenu=Menu;
template<class T> struct VclPtr {
    T* p=nullptr;
    VclPtr(T* t=nullptr):p(t){if(p)++p->refs;}
    VclPtr(const VclPtr& v):VclPtr(v.p){}
    VclPtr& operator=(VclPtr v){std::swap(v.p,p);return *this;}
    ~VclPtr(){if(p)--p->refs;}
    T* get()const{return p;}
    T* operator->()const{return p;}
    operator T*()const{return p;}
};
struct MenuItemData {
    sal_uInt16 nId;
    OUString aText,aCommandStr;
    MenuItemBits nBits;
    VclPtr<PopupMenu> pSubMenu;
    KeyCode aAccelKey;
    bool bChecked,bEnabled,bVisible;
};
struct MenuItemList {
    std::vector<std::unique_ptr<MenuItemData>> maItemList;
    size_t size()const{return maItemList.size();}
    // LIST
};
std::function<void()> dispatch;
Menu* expectedOwner=nullptr;
sal_uInt16 expectedId=0;
struct Menu {
    int refs=0;
    bool disposed=false;
    std::unique_ptr<MenuItemList> pItemList=std::make_unique<MenuItemList>();
    MenuItemList* GetItemList()const{return pItemList.get();}
    sal_uInt16 GetItemCount()const;
    sal_uInt16 GetItemId(sal_uInt16)const;
    MenuItemBits GetItemBits(sal_uInt16)const;
    PopupMenu* GetPopupMenu(sal_uInt16)const;
    KeyCode GetAccelKey(sal_uInt16)const;
    bool IsItemChecked(sal_uInt16)const;
    bool IsItemEnabled(sal_uInt16)const;
    OUString GetItemText(sal_uInt16)const;
    OUString GetItemCommand(sal_uInt16)const;
    bool isDisposed()const{return disposed;}
    void HandleMenuCommandEvent(Menu* owner,sal_uInt16 id){
        if(expectedOwner) assert(owner==expectedOwner && id==expectedId);
        dispatch();
    }
    void HandleMenuActivateEvent(Menu*){dispatch();}
    void HandleMenuDeActivateEvent(Menu*){}
};
// MODEL
struct Tool251 {};
Tool251 swriterTools[1],scalcTools[1],sdrawTools[1];
struct Context251 {Menu* root;VclPtr<Menu>* selected;sal_uInt16 id;};
Context251* context251=nullptr;
bool visible251(Menu* m,unsigned i){return m->GetItemList()->GetDataFromPos(i)->bVisible;}
struct DisplayRow {
    std::string text,shortcut;
    int sub,enabled,kind,checked;
    unsigned mnemonic;
    bool operator==(const DisplayRow&)const=default;
};
std::vector<DisplayRow> output;
std::vector<void*> callbacks;
void (*destroyNow)(void*)=nullptr;
void native_add(void*,const char* text,int sub,int enabled,int kind,int checked,unsigned mnemonic,const char* shortcut,void* cb){
    output.push_back({text?text:"",sub||!shortcut?"":shortcut,sub,enabled,kind,checked,mnemonic});
    assert(bool(cb)==bool(enabled));
    if(cb){if(destroyNow)destroyNow(cb);else callbacks.push_back(cb);}
}
// PANELS
void drain(void(*release)(void*)){
    std::reverse(callbacks.begin(),callbacks.end());
    for(auto p:callbacks) release(p);
    callbacks.clear();
}
// Replay each installed sibling group through actual native binding code.
// This fixture ends at the VCL event boundary. It cannot validate UNO effects.
void installed(){
    unsigned total=0, count;
    int popup;
    while(std::cin>>popup>>count){
        assert(count>0 && count<65536);
        Menu root,child;
        std::vector<std::unique_ptr<Menu>> submenus;
        for(unsigned i=0;i<count;++i){
            int cascade;
            std::string command;
            assert(std::cin>>cascade>>std::quoted(command));
            auto row=std::make_unique<MenuItemData>();
            row->nId=i+1;
            row->aCommandStr.assign(command.begin(),command.end());
            row->aText=row->aCommandStr;
            row->bVisible=row->bEnabled=true;
            if(cascade) row->pSubMenu=submenus.emplace_back(std::make_unique<Menu>()).get();
            child.pItemList->maItemList.push_back(std::move(row));
        }
        VclPtr<Menu> selected;
        Context251 context{&root,&selected,0};
        if(popup) context251=&context;
        output.clear();
        New::populate(&root,&child,nullptr);
        assert(callbacks.size()==count && output.size()==count);
        for(unsigned i=0;i<count;++i){
            auto* row=child.pItemList->maItemList[i].get();
            int fired=0;
            dispatch=[&]{++fired;};
            expectedOwner=&child;
            expectedId=row->nId;
            assert(output[i].text==menuText251(MnemonicGenerator::EraseAllMnemonicChars(row->aText)));
            assert(bool(output[i].sub)==bool(row->pSubMenu.get()));
            if(output[i].sub){
                auto binding=static_cast<New::Binding*>(callbacks[i])->action();
                assert(binding.owner.get()==&child && binding.id==expectedId);
                New::native_fill(callbacks[i],nullptr);
                assert(fired==1);
            }else{
                New::native_activate(callbacks[i]);
                if(popup) assert(!fired && context.id==expectedId && selected.get()==&child);
                else assert(fired==1);
            }
            ++total;
        }
        drain(New::native_free);
        expectedOwner=nullptr;
        context251=nullptr;
        dispatch={};
        child.pItemList->maItemList.clear();
    }
    assert(std::cin.eof());
    if(total) std::cout<<"native menu bindings: "<<total<<"\n";
}
int main(){
    installed();
    output.clear();
    comparisons=conversions=0;
    Menu sub,root,child;
    for(unsigned i=0;i<128;++i){
        auto p=std::make_unique<MenuItemData>();
        p->nId=(i%13==12)?0:i+1;
        p->aText=i%2?u"~~Show ~All":u"~Zoom";
        p->aAccelKey.code=i%3;
        p->bVisible=i%7!=6;
        p->bEnabled=i%5!=4;
        p->bChecked=i%3==2;
        p->nBits=MenuItemBits(i%8);
        if(i%4==1)p->pSubMenu=&sub;
        if(i==6)p->aCommandStr=u".uno:DataMenu";
        child.pItemList->maItemList.push_back(std::move(p));
    }
    Old::populate(&root,&child,nullptr);
    assert(Old::moduleTools(&child)==scalcTools);
    auto expected=output;
    int previous=comparisons,labels=conversions;
    auto rows=callbacks.size();
    std::vector<sal_uInt16> ids;
    for(auto p:callbacks)ids.push_back(static_cast<Old::Binding*>(p)->id);
    drain(Old::native_free);
    assert(!root.refs && !child.refs);
    comparisons=conversions=0;
    output.clear();
    New::populate(&root,&child,nullptr);
    assert(New::moduleTools(&child)==scalcTools);
    assert(!comparisons && conversions<labels && output==expected && callbacks.size()==rows);
    std::set<void*> blocks;
    for(size_t i=0;i<rows;++i){
        auto row=static_cast<New::Binding*>(callbacks[i]);
        auto action=row->action();
        assert(action.id==ids[i] && action.owner.get()==&child && action.root.get()==&root);
        blocks.insert(row->block);
    }
    assert(blocks.size()==(rows+7)/8 && root.refs==int(blocks.size()) && child.refs==root.refs);
    std::cout<<"Visible rows "<<output.size()<<", ID comparisons "<<previous<<" -> "<<comparisons
        <<", shortcut labels "<<labels<<" -> "<<conversions<<", callback allocations "<<rows<<" -> "<<blocks.size()<<"\n";
    // Revalidate after posting. A disabled command must not fire.
    auto first=child.pItemList->GetDataFromPos(0);
    first->bEnabled=false;
    New::native_activate(callbacks[0]);
    first->bEnabled=true;
    int fired=0;
    dispatch=[&]{
        ++fired;
        drain(New::native_free);
        assert(root.refs && child.refs);
    };
    New::native_activate(callbacks[0]);
    assert(fired==1 && !root.refs && !child.refs);
    New::populate(&root,&child,nullptr);
    New::native_fill(callbacks[1],nullptr);
    assert(fired==2 && !root.refs && !child.refs);
    destroyNow=New::native_free;
    New::populate(&root,&child,nullptr);
    assert(!root.refs && !child.refs);
    destroyNow=nullptr;
    VclPtr<Menu> selected;
    Context251 context{&root,&selected,0};
    context251=&context;
    New::populate(&root,&child,nullptr);
    New::native_activate(callbacks[0]);
    drain(New::native_free);
    assert(context.id==1 && selected.get()==&child && child.refs==1 && !root.refs);
}
