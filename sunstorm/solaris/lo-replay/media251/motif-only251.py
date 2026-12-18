"""Specialize the generated overlay only for the dedicated Motif image."""
from pathlib import Path
for name,count in [('menu',2),('menubarwindow',5),('toolbarlayoutmanager',4)]:
    p=Path(name+'251.cxx')
    s=p.read_text()
    assert s.count('getenv("SST251_MOTIF")')==count
    s=s.replace('getenv("SST251_MOTIF")','true')
    def span(start,end,new=''):
        global s
        assert s.count(start)==1,start
        i=s.index(start)
        j=s.index(end,i+len(start))
        s=s[:i]+new+s[j:]
    if name=='menu':
        # Keep the application menu model and selection protocol. The only
        # popup presentation in this overlay goes through the Xt plugin.
        s='#include <dlfcn.h>\n#include <cstdio>\n#include <vcl/sysdata.hxx>\n'+s
        span('sal_uInt16 PopupMenu::ImplExecute(', 'sal_uInt16 PopupMenu::ImplCalcVisEntries(',
             '#include "motif-context251.inc"\n')
    if name=='toolbarlayoutmanager':
        # Private builders invoked only from the suppressed static toolbar path.
        span('void ToolbarLayoutManager::implts_createAddonsToolBars()', 'void ToolbarLayoutManager::implts_createCustomToolBar( ')
    if name=='menubarwindow':
        span('    Window( pParent, 0 ),','\n{','    Window( pParent, 0 )')
        span('    m_aCloseBtn->maImage =','    ImplInitStyleSettings();')
        span('    m_aCloseBtn->RemoveEventListener','    RemoveEventListener')
        span('    return m_aCloseBtn->getMinSize();','\n}', '    static const Size empty(0,0); return empty;')
        span('IMPL_LINK_NOARG(MenuBarWindow, CloseHdl','IMPL_LINK( MenuBarWindow, ShowHideListener')
        span('    m_aCloseBtn->InsertItem(ToolBoxItemId(nId)', '    LayoutChanged();')
        span('        if( aRect.IsEmpty() )\n        {\n            aRect = m_aCloseBtn', '\n    }')
        span('    ToolBox::ImplToolItems::size_type nPos = m_aCloseBtn','    LayoutChanged();','    m_aAddButtons.erase(nId);\n')
        for fn,body in [('HighlightItem',''),('HandleKeyEvent','return false;'),('MouseButtonDown',''),('MouseMove',''),('LayoutChanged','Invalidate();')]:
            i=s.index('\n{',s.index('MenuBarWindow::'+fn+'('))
            j=s.index('\n}',i)
            s=s[:i]+'\n{ '+body+s[j:]
        # Remaining references must occur exclusively in compile-time dead branches.
        for fn,body in [('Paint','native251(this,m_pMenu.get());'),('Resize','Invalidate();'),('ShowButtons',''),('SetMenu','native251(this,nullptr); m_pMenu=pMen; Invalidate();')]:
            i=s.index('\n{',s.index('MenuBarWindow::'+fn+'('))
            j=s.index('\n}',i)
            s=s[:i]+'\n{ '+body+s[j:]
        assert not any(n+'->' in s for n in ['m_aCloseBtn','m_aFloatBtn','m_aHideBtn'])
    p.write_text(s)
