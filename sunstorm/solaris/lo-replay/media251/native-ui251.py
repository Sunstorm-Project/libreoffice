# SPDX-License-Identifier: MPL-2.0
"""Generate the dedicated Motif overlay from the upstream UI sources."""
from pathlib import Path as P
import sys

src,work=map(P,sys.argv[1:])
m=P.cwd()

def replace(s,a,b):
    if s.count(a)!=1:
        raise ValueError(('review native overlay',a,s.count(a)))
    return s.replace(a,b)


def cut(s,start,end,body=''):
    if s.count(start)!=1:
        raise ValueError(('review native span',start))
    i=s.index(start)
    return s[:i]+body+s[s.index(end,i+len(start)):]


def method(s,signature,body):
    if s.count(signature)!=1:
        raise ValueError(('review native method',signature))
    i=s.index('\n{',s.index(signature))
    return s[:i]+'\n{ '+body+s[s.index('\n}',i):]


def menubar(s):
    s=cut(s,'    Window( pParent, 0 ),','\n{','    Window( pParent, 0 )')
    s=cut(s,'    m_aCloseBtn->maImage =','    ImplInitStyleSettings();')
    s=cut(s,'    m_aCloseBtn->RemoveEventListener','    RemoveEventListener')
    s=cut(s,'    return m_aCloseBtn->getMinSize();','\n}', '    static const Size empty(0,0); return empty;')
    s=cut(s,'IMPL_LINK_NOARG(MenuBarWindow, CloseHdl','IMPL_LINK( MenuBarWindow, ShowHideListener')
    s=cut(s,'    m_aCloseBtn->InsertItem(ToolBoxItemId(nId)', '    LayoutChanged();')
    s=cut(s,'        if( aRect.IsEmpty() )\n        {\n            aRect = m_aCloseBtn', '\n    }')
    s=cut(s,'    ToolBox::ImplToolItems::size_type nPos = m_aCloseBtn','    LayoutChanged();','    m_aAddButtons.erase(nId);\n')
    for fn,body in (
        ('HighlightItem',''),('HandleKeyEvent','return false;'),
        ('MouseButtonDown',''),('MouseMove',''),('LayoutChanged','Invalidate();'),
        ('Paint','native251(this,m_pMenu.get());'),('Resize','Invalidate();'),('ShowButtons',''),
        ('SetMenu','native251(this,nullptr); m_pMenu=pMen; Invalidate();')):
        s=method(s,'MenuBarWindow::'+fn+'(',body)
    if any(n+'->' in s for n in ('m_aCloseBtn','m_aFloatBtn','m_aHideBtn')):
        raise ValueError('legacy menubar controls still referenced')
    return replace(s,'void MenuBarWindow::dispose()\n{',
                   'void MenuBarWindow::dispose()\n{\n    native251(this,nullptr);')


def overlay(lib, directory, files):
    obj=work/'CxxObject'/directory
    if directory in ('vcl/source/control','framework/source/uielement','framework/source/dispatch'):
        body=(m/(lib+'.native')).read_text()
    else:
        body=(work/'LinkTarget/Library'/(lib+'.so.objectlist')).read_text()
    for name in files:
        s=(src/directory/(name+'.cxx')).read_text()
        if name=='toolbarlayoutmanager':
            for fn in ('createStaticToolbars','requestToolbar','createToolbar','showToolbar'):
                s=method(s,'ToolbarLayoutManager::'+fn+'(',
                         '' if fn=='createStaticToolbars' else 'return false;')
            s=cut(s,'void ToolbarLayoutManager::implts_createAddonsToolBars()',
                  'void ToolbarLayoutManager::implts_createCustomToolBar( ')
        elif name=='menubarmanager':
            # Both the menu bar and standalone popup use Motif controls.
            s=replace(s,'m_sIconTheme( SvtMiscOptions::GetIconTheme() )',
                      'm_sIconTheme()')
            s=replace(s,'    RetrieveImageManagers();','')
            s=replace(s,'if ( bItemShowMenuImages )','if ( false && bItemShowMenuImages )')
            start=s.index('    // Check if some modes have changed so we have to update our menu images')
            end=s.index('    // Try to map commands to labels',start)
            s=s[:start]+s[end:]
        elif name=='closedispatcher':
            # The local-only registry omits BridgeFactory. Retain frame analysis,
            # document close vetoes, and shutdown of the last frame upstream.
            start=s.index('    // Check for existing UNO connections.')
            end=s.index('    // a) If the current frame',start)
            assert s[start:end].count('BridgeFactory::create(xContext)')==1
            assert s[start:end].count('bridgeFac->getExistingBridges().hasElements()')==1
            s=s[:start]+'    constexpr bool bHasActiveConnections = false;\n\n'+s[end:]
        elif name=='Theme':
            # Only the native 8-bit lab overlay. Preserve highlight and focus colors.
            s=replace(s,'        aSecondColor.DecreaseLuminance(15);',
                      '        if (!getenv("SST251_MOTIF")) aSecondColor.DecreaseLuminance(15);')
        elif name=='scrbar':
            marker='ScrollBar::ScrollBar( vcl::Window* pParent, WinBits nStyle ) :'
            s=replace(s,marker,'#include "scroll251.inc"\n'+marker)
            s=replace(s,'void ScrollBar::dispose()\n{','void ScrollBar::dispose()\n{\n    sync251(this,false);')
            marker='void ScrollBar::Paint(vcl::RenderContext& rRenderContext, const tools::Rectangle&)\n{'
            # Screen controls are always Motif. Keep the document's separate
            # ScrollBar::Draw path for printing and offscreen representations.
            s=replace(s,marker+'\n    ImplDraw(rRenderContext);',marker+"""
    if (!rRenderContext.ImplIsRecordLayout()) sync251(this,true);""")
            s=replace(s,'        ImplDraw(*GetOutDev());','        sync251(this,true);')
            marker='void ScrollBar::StateChanged( StateChangedType nType )\n{'
            s=replace(s,marker,marker+"""
    if(nType==StateChangedType::Visible && !IsReallyVisible()) sync251(this,false);""")
            marker='        if ( IsReallyVisible() && IsUpdateMode() )\n            ImplCalc();'
            s=replace(s,marker,"""        if ( IsReallyVisible() && IsUpdateMode() ) {
            ImplCalc();
            Invalidate();
        }""")
        elif name=='status':
            marker='    mpImplData->mpVirDev = VclPtr<VirtualDevice>::Create( *GetOutDev() );'
            s=replace(s,marker,'')
            marker='    mpImplData->mpVirDev->SetFont(GetFont());'
            s=replace(s,marker,'    if (!mpImplData->mpVirDev) return;\n'+marker)
            marker='        mpImplData->mpVirDev->SetOutputSizePixel(aTextRectSize);'
            s=replace(s,marker,"""        if (!mpImplData->mpVirDev) {
            mpImplData->mpVirDev = VclPtr<VirtualDevice>::Create( *GetOutDev() );
            ImplInitSettings();
        }
"""+marker)
            marker='            ImplDrawItem(rRenderContext, bOffscreen, i);'
            s=replace(s,marker,"""            ImplDrawItem(rRenderContext, bOffscreen &&
                bool(mvItemList[i]->mnBits & StatusBarItemBits::UserDraw), i);""")
            s=replace(s,'        if (!bOffscreen)\n            rRenderContext.Erase(rRect);','')
            marker='        // draw text\n        if (GetStyle() & WB_RIGHT)'
            s=replace(s,marker,'        rRenderContext.Erase(rRect);\n'+marker)
        elif name=='brdwin':
            s='#include <dlfcn.h>\n'+s
            marker='void ImplBorderWindow::Resize()'
            s=replace(s,marker,"""static int dock251(void *menu,int x=0,int y=0,int w=0,int h=0,int place=0) {
    using Dock=int(*)(void*,int,int,int,int,int);
    static void *module=dlopen("libvclplug_genlo.so",RTLD_LAZY);
    static Dock fn=module ? reinterpret_cast<Dock>(dlsym(module,"sst251_dock")) : nullptr;
    if(!fn) { fprintf(stderr,"Motif: missing sst251_dock\\n"); return 0; }
    return fn(menu,x,y,w,h,place);
}
"""+marker)
            marker='    GetBorder( pClientWindow->mpWindowImpl->mnLeftBorder,'
            pos=s.index(marker,s.index('void ImplBorderWindow::Resize()'))
            s=s[:pos]+"""    if(mpMenuBarWindow) {
        auto origin=OutputToScreenPixel(Point(nLeftBorder,nTopBorder));
        int height=mbMenuHide ? 0 : aSize.Height()-nTopBorder-nBottomBorder;
        if(mpNotebookBar && mpNotebookBar->IsVisible()) {
            auto extra=mpNotebookBar->GetSizePixel().Height();
            origin.AdjustY(extra);
            height-=extra;
        }
        dock251(mpMenuBarWindow.get(),origin.X(),origin.Y(),aSize.Width()-nLeftBorder-nRightBorder,height,1);
    }
"""+s[pos:]
            marker='        rTopBorder += mpMenuBarWindow->GetSizePixel().Height();'
            s=replace(s,marker,'    {\n'+marker+'\n        rLeftBorder += dock251(mpMenuBarWindow.get());\n    }')
        elif name=='menu':
            # Keep the VCL command model. Motif owns presentation and key handling.
            s=replace(s,'tools::Long nHeight = ImplCalcSize(*pMenuBarWindow).Height();',
                      'tools::Long nHeight = 64;')
            s=method(s,'bool MenuBar::ImplHandleKeyEvent( const KeyEvent& rKEvent )','return false;')
            s=cut(s,'sal_uInt16 PopupMenu::ImplExecute(', 'sal_uInt16 PopupMenu::ImplCalcVisEntries(',
                  '#include "motif-context251.inc"\n')
            s='#include <dlfcn.h>\n#include <cstdio>\n#include <vcl/sysdata.hxx>\n'+s
        elif name=='menubarwindow':
            s=replace(s,'// document closing button','''#include <dlfcn.h>
#include <vcl/sysdata.hxx>
#include <brdwin.hxx>
#include "toolbar-source251.inc"
// Query the model before its Motif pane is posted. No VCL popup exists.
struct MenuVisibility251 : Menu {
    static bool visible(const Menu* menu, sal_uInt16 pos) {
        auto check=&MenuVisibility251::ImplIsVisible;
        return (menu->*check)(pos);
    }
};
using BarChanges251=std::vector<std::pair<OUString,bool>>;
namespace framework {
    SAL_DLLPRIVATE bool hasBarChanges251();
    SAL_DLLPRIVATE bool snapshotBars251(css::frame::XFrame*,BarChanges251&);
}
static void native251(MenuBarWindow *w, MenuBar *bar) {
    using Hook=int(*)(void*,MenuBar*,unsigned long,int,int,int,bool(*)(const Menu*,sal_uInt16),ToolbarSource251,ListenTools251,const BarChanges251&,EntryAction251,bool);
    static void *module=dlopen("libvclplug_genlo.so",RTLD_LAZY);
    static Hook fn=module ? reinterpret_cast<Hook>(dlsym(module,"sst251_ui_v4")) : nullptr;
    if (!fn) { fprintf(stderr,"missing sst251_ui_v4\\n"); return; }
    if (!bar) { fn(w,nullptr,0,0,0,0,nullptr,toolbarSource251,listenTools251,{},entryAction251,false); return; }
    auto *sys=w->GetSystemData();
    if (!sys) { fprintf(stderr,"Motif: missing menu bar X11 system data\\n"); return; }
    auto p=w->OutputToScreenPixel(Point(0,0));
    BarChanges251 bars;
    bool focusFind=false;
    if(framework::hasBarChanges251()) {
        auto frame=toolbarSource251(w,nullptr);
        if(frame.is()) focusFind=framework::snapshotBars251(frame.get(),bars);
    }
    int height=fn(w,bar,sys->GetWindowHandle(w->ImplGetFrame()),p.X(),p.Y(),w->GetOutputSizePixel().Width(),MenuVisibility251::visible,toolbarSource251,listenTools251,bars,entryAction251,focusFind);
    if (height<=0 && w->GetOutputSizePixel().Width()>0 && bar->GetItemCount())
        fprintf(stderr,"Motif: cannot create menu bar and toolbars\\n");
    if (height>0 && height!=w->GetOutputSizePixel().Height()) {
        w->SetHeight(height);
        if (auto *border=dynamic_cast<ImplBorderWindow*>(w->GetParent()))
            border->UpdateMenuHeight();
    }
}
// document closing button''')
            s=menubar(s)
        else:
            raise ValueError(('unhandled native overlay',name))
        (m/(name+'251.cxx')).write_text('#include <cstdlib>\n'+s)
        body=replace(body,str(obj/(name+'.o')),str(m/(name+'251.o')))
    (m/(lib+'.native')).write_text(body)
overlay('libvcllo','vcl/source/window',['menu','menubarwindow','brdwin','status'])
overlay('libvcllo','vcl/source/control',['scrbar'])
overlay('libfwklo','framework/source/layoutmanager',['toolbarlayoutmanager'])
overlay('libsfxlo','sfx2/source/sidebar',['Theme'])

overlay('libfwklo','framework/source/uielement',['menubarmanager'])
overlay('libfwklo','framework/source/dispatch',['closedispatcher'])
