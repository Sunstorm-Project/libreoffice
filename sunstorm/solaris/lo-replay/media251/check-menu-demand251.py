"""Exercise the generated submenu lifecycle against a counted factory."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

transform = runpy.run_path(str(Path(__file__).with_name('defer-menu251.py')))['transform']
s = transform(Path(sys.argv[1]).read_text())
planned = len(sys.argv) > 2
if planned:
    # Compare the exact candidate used in the link with a fresh generation.
    manager = runpy.run_path(str(Path(__file__).with_name('menu-plan251.py')))['manager']
    s = manager(s)
    if s != Path(sys.argv[2]).read_text():
        raise ValueError('different generated menu manager')
start = s.index('    m_bActive = false;', s.index('MenuBarManager::MenuBarManager('))
ctor = s[start:s.index('    FillMenuManager(', start)]
start = s.index('    if (!m_xPopupMenuControllerFactory.is())', s.index('void MenuBarManager::FillMenuManager('))
pending = s[start:s.index('    // Add root as ui configuration listener', start)]
start = s.index('    {\n        SolarMutexGuard guard251;', s.index('IMPL_LINK( MenuBarManager, Activate,'))
activate = s[start:s.index('    css::uno::ContextLayer', start)]
code = r'''
#include <cassert>
#include <cstdlib>
#include <stdexcept>
struct SolarMutexGuard {};
namespace rtl { template<class T> struct Reference { Reference(T*) {} }; }
constexpr auto operator""_ustr(const char16_t* p, size_t) {return p;}
namespace css::uno {struct RuntimeException { RuntimeException(const char16_t*) {} };}
struct Menu { bool root; bool IsMenuBar() {return root;} };
static bool accessible, missing, fail, recurse;
static int calls, opened;
struct Rows {
    bool pending = false;
    bool is() const {return pending;}
    void clear(){pending = false;}
};
static bool brokenRows;
struct MenuPlan251 {
    static void open(Menu* menu,int module,Rows rows,int provider){
        assert(!menu->root && rows.is() && module==4 && provider==3);
        ++opened;
        if(brokenRows)throw 2;
    }
};
namespace MiscSettings { bool GetEnableATToolSupport(){return accessible;} }
namespace frame {
struct thePopupMenuControllerFactory {
    bool available=false;
    bool is() const { return available; }
    static thePopupMenuControllerFactory get(int){++calls; return {!missing};}
};
}
struct MenuBarManager {
    bool m_bActive, m_bDisposed=false;
    Menu *m_pVCLMenu;
    int m_xContext=1,m_xFrame=2,m_xDispatchProvider=3,m_aModuleIdentifier=4;
    int fills=0, handlers=0;
    Rows m_xDeferredItemContainer;
    frame::thePopupMenuControllerFactory m_xPopupMenuControllerFactory;
    void dispose(){m_bDisposed=true;}
    void SetHdl(){++handlers;}
    MenuBarManager(Menu* pMenu,bool bHasMenuBar=true,bool bDelete=false):m_pVCLMenu(pMenu){
''' + ctor + '''
        FillMenuManager(pMenu,2,3,4,bDelete);
    }
    void FillMenuManager(Menu* menu,int f,int p,int m,bool){
''' + pending + '''
        assert(f==2 && p==3 && m==4);
        ++fills;
        if(recurse)assert(!activate(menu));
        if(fail)throw 1;
        SetHdl();
    }
    bool activate(Menu* pMenu){
''' + activate + '''
        return true;
    }
};
int main(){
    Menu child{false},root{true};
    unsetenv("SST251_DEFER_MENU");
    assert(MenuBarManager(&child).fills==1);
    setenv("SST251_DEFER_MENU","1",1);
    assert(MenuBarManager(&root).fills==1);
    assert(MenuBarManager(&child,false).fills==1);
    assert(MenuBarManager(&child,true,true).fills==1);
    accessible=true;
    assert(MenuBarManager(&child).fills==1);
    accessible=false;
    calls=0;
    MenuBarManager m(&child),closed(&child);
    assert(!calls && !m.fills && m.handlers==1);
#ifdef CHECK_ROWS
    m.m_xDeferredItemContainer.pending=true;
    closed.m_xDeferredItemContainer.pending=true;
#endif
    closed.dispose();
    assert(!closed.activate(&child) && !calls);
    missing=true;
    try {m.activate(&child);assert(false);}catch(css::uno::RuntimeException const&){}
    assert(!m.fills && !m.m_bActive);
    assert(opened==0);
    missing=false;recurse=true;
    assert(m.activate(&child) && m.activate(&child) && m.fills==1 && calls==2);
#ifdef CHECK_ROWS
    assert(opened==1 && !m.m_xDeferredItemContainer.is());
    MenuBarManager badRows(&child);
    badRows.m_xDeferredItemContainer.pending=true;
    brokenRows=true;
    try {badRows.activate(&child);assert(false);}catch(int error){assert(error==2);}
    assert(opened==2 && badRows.m_bDisposed && !badRows.fills && !badRows.activate(&child));
    brokenRows=false;
#endif
    MenuBarManager broken(&child);
    fail=true;
    try {broken.activate(&child);assert(false);}catch(int){}
    assert(broken.m_bDisposed && !broken.activate(&child));
}
'''
if planned:
    code = '#define CHECK_ROWS\n' + code
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'test'
    subprocess.run(['c++','-std=c++20','-x','c++','-','-o',binary],input=code,text=True,check=True)
    subprocess.run([binary],check=True)
