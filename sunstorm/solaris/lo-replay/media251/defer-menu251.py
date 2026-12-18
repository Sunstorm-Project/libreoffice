from pathlib import Path
s=Path('menubarmanager251.cxx').read_text()
ctor='    m_xPopupMenuControllerFactory = frame::thePopupMenuControllerFactory::get(m_xContext);'
assert s.count(ctor)==1
s=s.replace(ctor,'''    // Native cascades activate their VCL popup before reading its items.
    // Keep the root and assistive technology paths eager.
    if (bHasMenuBar && !pMenu->IsMenuBar() && !bDelete &&
        !MiscSettings::GetEnableATToolSupport() && std::getenv("SST251_DEFER_MENU"))
    {
        m_xFrame=rFrame;
        m_bActive=false;
        m_bDeleteMenu=false;
        m_bShowMenuImages=false;
        m_pVCLMenu=pMenu;
        m_xDispatchProvider=rDispatchProvider;
        m_aModuleIdentifier=rModuleIdentifier;
        SetHdl();
        return;
    }
'''+ctor)
key='    if ( pMenu != m_pVCLMenu )\n        return true;'
pos=s.index(key,s.index('IMPL_LINK( MenuBarManager, Activate,'))+len(key)
s=s[:pos]+'''
    if (m_bDisposed) return true;
    if (m_bHasMenuBar && !m_xPopupMenuControllerFactory.is())
    {
        SolarMutexGuard guard;
        m_xPopupMenuControllerFactory=frame::thePopupMenuControllerFactory::get(m_xContext);
        auto frame251=m_xFrame;
        auto provider251=m_xDispatchProvider;
        auto module251=m_aModuleIdentifier;
        FillMenuManager(pMenu,frame251,provider251,module251,false);
    }
'''+s[pos:]
Path('defer-menu251.cxx').write_text('#include <cstdlib>\n'+s)
s=Path('command-cache251.list').read_text()
assert s.count('/out/media251/menubarmanager251.o')==1
Path('defer-menu251.list').write_text(s.replace('/out/media251/menubarmanager251.o','/out/media251/defer-menu251.o'))
