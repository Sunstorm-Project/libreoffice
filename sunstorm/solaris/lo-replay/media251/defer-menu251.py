"""Defer manager population until the Motif cascade requests its rows."""
from pathlib import Path
import sys


def transform(s):
    ctor = '    m_xPopupMenuControllerFactory = frame::thePopupMenuControllerFactory::get(m_xContext);'
    stamp = '    m_bActive           = false;'
    root = '    // Add root as ui configuration listener'
    guard = '    if ( pMenu != m_pVCLMenu )\n        return true;'
    if any(s.count(k) != 1 for k in (ctor, stamp, root)):
        raise ValueError('Review manager construction')
    if s.count('if ( bAccessibilityEnabled || pMenu->IsMenuBar())') != 1 or \
            s.count('if ( bAccessibilityEnabled && CreatePopupMenuController(') != 1:
        raise ValueError('Review live controller enumeration for unopened menus')
    # Keep the normal owner, frame, settings, module and dispatch setup.
    # Only a non-owning child of a menubar can have a pending factory.
    s = s.replace(ctor, '''    m_bActive = false;
    if (!bHasMenuBar || bDelete || pMenu->IsMenuBar() ||
        MiscSettings::GetEnableATToolSupport() || !std::getenv("SST251_DEFER_MENU"))
    {
    ''' + ctor + '''
        if (!m_xPopupMenuControllerFactory.is())
            throw css::uno::RuntimeException(u"Missing popup controller factory"_ustr);
    }''')
    s = s.replace(stamp, '    // Active state is owned by the constructor and activation handlers.')
    s = s.replace(root, '''    if (!m_xPopupMenuControllerFactory.is())
    {
        SetHdl();
        return;
    }

''' + root)
    pos = s.index(guard, s.index('IMPL_LINK( MenuBarManager, Activate,')) + len(guard)
    # Popup enumeration reports live controllers only. Unopened children
    # never have a live controller with accessibility disabled.
    return '#include <cstdlib>\n' + s[:pos] + '''
    {
        SolarMutexGuard guard251;
        if (m_bDisposed || m_bActive) return false;
        if (!m_xPopupMenuControllerFactory.is())
        {
            rtl::Reference<MenuBarManager> hold251(this);
            m_bActive = true;
            try
            {
                auto factory251 = frame::thePopupMenuControllerFactory::get(m_xContext);
                if (!factory251.is())
                    throw css::uno::RuntimeException(u"Missing popup controller factory"_ustr);
                if (m_bDisposed || pMenu != m_pVCLMenu)
                {
                    m_bActive = false;
                    return false;
                }
                m_xPopupMenuControllerFactory = factory251;
                auto frame251 = m_xFrame;
                auto provider251 = m_xDispatchProvider;
                auto module251 = m_aModuleIdentifier;
                FillMenuManager(pMenu, frame251, provider251, module251, false);
            }
            catch (...)
            {
                m_bActive = false;
                // A failed lookup can be retried. A partial tree must
                // never be exposed on a later activation.
                if (m_xPopupMenuControllerFactory.is() && !m_bDisposed)
                    dispose();
                throw;
            }
            m_bActive = false;
            if (m_bDisposed || pMenu != m_pVCLMenu) return false;
        }
    }
''' + s[pos:]


if __name__ == '__main__':
    source = Path('menubarmanager251.cxx')
    target = Path('defer-menu251.cxx')
    if len(sys.argv) > 1:
        source, target = map(Path, sys.argv[1:])
    target.write_text(transform(source.read_text()))
    if len(sys.argv) == 1:
        original = '/out/media251/menubarmanager251.o'
        listing = Path('command-cache251.list').read_text()
        if listing.count(original) != 1:
            raise ValueError('Review menu link inputs')
        Path('defer-menu251.list').write_text(listing.replace(original, '/out/media251/defer-menu251.o'))
