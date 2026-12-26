# SPDX-License-Identifier: MPL-2.0
"""Generate the managed menubar path from the verified 182 manager and 26.8 wrapper."""
from pathlib import Path
import sys

here = Path(__file__).resolve().parent


def scope_policy(s):
    # A recursive fill has its own module. Keep the provider local to that
    # call and release it before the next activation.
    marker = 'void MenuPlan251::fill('
    old = 'includeRow251(aCommandURL, rModuleIdentifier)'
    new = 'includeRow251(aCommandURL, rModuleIdentifier, policy251)'
    decl = '    css::uno::Reference<css::uno::XInterface> policy251;'
    if s.count(marker) != 1:
        raise ValueError('review menu fill')
    reserve = 'plan->reserve(nId, xIndexContainer, aModuleIdentifier, aCommandURL)'
    scoped = reserve[:-1] + ',\n                                aModuleIdentifier == rModuleIdentifier ? &policy251 : nullptr)'
    if s.count(scoped) != 1:
        s = once(s, reserve, scoped)
    if s.count(new) == 1 and s.count(decl) == 1 and old not in s:
        return s
    body = s.index('{', s.index(marker)) + 1
    return once(s[:body] + '\n' + decl + s[body:], old, new)


def once(s, before, after):
    if s.count(before) != 1:
        raise ValueError(('review menu source', before))
    return s.replace(before, after)


def header(s):
    # Preserve the existing constructor, data members and layout. Only the
    # managed wrapper uses the additional overload.
    s = once(s, 'class MenuBarManager final :', 'struct MenuPlan251;\nclass MenuBarManager final :')
    i = s.index('        MenuBarManager(')
    j = s.index('        virtual ~MenuBarManager()', i)
    ctor = once(s[i:j], 'bool bHasMenuBar = true );', 'bool bHasMenuBar, MenuPlan251* plan );')
    s = s[:j]+ctor+s[j:]
    i = s.index('        void FillMenuManager(')
    j = s.index('        void SetItemContainer(', i)
    method = once(s[i:j], 'bool bDelete );', 'bool bDelete, MenuPlan251* plan );')
    return once(s, '    private:\n', '    private:\n        friend struct MenuPlan251;\n'+method)


def wrapper(s):
    marker = '#include <uielement/menubarwrapper.hxx>'
    s = once(s, marker, marker+'\n#include "menu-plan251.hxx"')
    start = s.index('    bool bMenuOnly( false );')
    end = s.index('    if ( !bMenuOnly )', start)
    arg = s[start:end]
    s = s[:start]+s[end:]
    marker = '    Reference< XURLTransformer > xTrans;'
    s = once(s, marker, arg+'    MenuPlan251 plan251;\n'+marker)
    s = once(s, 'MenuBarManager::FillMenuWithConfiguration( nId, pVCLMenuBar, aModuleIdentifier, m_xConfigData, xTrans );',
             'MenuPlan251::configure(nId, pVCLMenuBar, aModuleIdentifier, m_xConfigData,\n'
             '                                   xTrans, bMenuOnly ? nullptr : &plan251);')
    return once(s, 'pVCLMenuBar,\n                                                              false );',
                'pVCLMenuBar,\n                                                              false, true, &plan251 );')


def manager(s):
    if 'auto factory251 =' not in s or 'SST251_DEFER_MENU' not in s:
        raise ValueError('expected generated 182 manager')
    marker = '#include <uielement/menubarmanager.hxx>'
    s = once(s, marker, marker+'\n#include "menu-plan251.hxx"\n#include <cstdio>')
    i = s.index('MenuBarManager::MenuBarManager(')
    j = s.index(' ):\n', i)
    s = s[:j]+''' ):
    MenuBarManager(rxContext, rFrame, _xURLTransformer, rDispatchProvider,
                   rModuleIdentifier, pMenu, bDelete, bHasMenuBar, nullptr)
{
}

'''+(here/'menu-plan251.inc').read_text()+'\n'+s[i:j]+', MenuPlan251* plan251'+s[j:]
    s = once(s, 'FillMenuManager( pMenu, rFrame, rDispatchProvider, rModuleIdentifier, bDelete );',
             'FillMenuManager( pMenu, rFrame, rDispatchProvider, rModuleIdentifier, bDelete, plan251 );')
    # The top-level menu owns pending settings changes. A child uses the
    # same strong reference only until its first successful materialization.
    s = once(s, '                FillMenuManager(pMenu, frame251, provider251, module251, false);',
             '''                if (m_xDeferredItemContainer.is())
                {
                    auto rows251 = m_xDeferredItemContainer;
                    MenuPlan251::open(pMenu, module251, rows251, provider251);
                    m_xDeferredItemContainer.clear();
                }
                if (!m_bDisposed && pMenu == m_pVCLMenu)
                    FillMenuManager(pMenu, frame251, provider251, module251, false);''')
    s = once(s, '                if (pMenuBarManager)\n                {\n                    pMenuBarManager->Activate',
             '''                // Motif activates a child explicitly on cascade. A parent
                // status refresh must not query a still unopened top-level pane.
                if (pMenu->IsMenuBar() && pMenuBarManager && pMenuBarManager->m_xDeferredItemContainer.is())
                    continue;
                if (pMenuBarManager)
                {
                    pMenuBarManager->Activate''')
    i = s.index('void MenuBarManager::FillMenuManager(')
    j = s.index(' )\n{', i)
    s = s[:j]+''' )
{
    FillMenuManager(pMenu, rFrame, rDispatchProvider, rModuleIdentifier, bDelete, nullptr);
}

'''+s[i:j]+', MenuPlan251* plan251'+s[j:]
    marker = '            if ( m_xPopupMenuControllerFactory.is() &&\n                 m_xPopupMenuControllerFactory->hasController( aItemCommand, aModuleIdentifier )'
    s = once(s, marker, '''            auto rows251 = plan251 ? plan251->take(nItemId) : Reference<XIndexAccess>();
'''+marker)
    marker = '                // Check if we have to create a popup menu for a uno based popup menu controller.'
    j = s.index(marker, s.index('auto rows251 = plan251 ?'))
    s = s[:j]+'''                // An existing popup controller may inspect the supplied
                // children as soon as it is created.
                if (rows251.is())
                    MenuPlan251::open(pPopup, aModuleIdentifier, rows251, xPopupMenuDispatchProvider);
'''+s[j:]
    marker = '                AddMenu(pSubMenuManager.get(), aItemCommand, nItemId);'
    s = once(s, marker, '''                if (rows251.is())
                {
                    if (pSubMenuManager->m_xPopupMenuControllerFactory.is())
                        throw css::uno::RuntimeException(u"Menu activation policy changed"_ustr);
                    pSubMenuManager->m_xDeferredItemContainer = std::move(rows251);
                }
'''+marker)
    i = s.index('void MenuBarManager::FillMenuWithConfiguration(')
    j = s.index(' )\n{', i)
    k = s.index('    sal_uInt16 nCount = pMenu->GetItemCount();', j)
    s = s[:j]+''' )
{
    MenuPlan251::configure(nId, pMenu, rModuleIdentifier, rItemContainer, rTransformer, nullptr);
}

void MenuPlan251::configure(sal_uInt16& nId, Menu* pMenu, const OUString& rModuleIdentifier,
                            const Rows& rItemContainer, const Reference<XURLTransformer>& rTransformer,
                            MenuPlan251* plan)
{
    // Policy traversal, add-on merging, accessibility and in-place menus
    // can inspect all descendants before the first native activation.
    AddonsOptions addons;
    const auto& instructions = addons.GetMergeMenuInstructions();
    bool disabled = SvtCommandOptions().HasEntriesDisabled();
    if (disabled || !instructions.empty() || !pMenu->IsMenuBar()
        || MiscSettings::GetEnableATToolSupport() || !std::getenv("SST251_DEFER_MENU"))
        plan = nullptr;
    fill(nId, pMenu, rModuleIdentifier, rItemContainer, {}, plan, false);
    MenuBarManager::MergeAddonMenus(pMenu, instructions, rModuleIdentifier);
    if (!disabled)
        return;

'''+s[k:]
    s = once(s, 'if ( MustBeHidden( pPopupMenu, rTransformer ))',
             'if ( MenuBarManager::MustBeHidden( pPopupMenu, rTransformer ))')
    i = s.index('void MenuBarManager::FillMenu(')
    j = s.index(' )\n{', i)
    s = s[:j]+''' )
{
    MenuPlan251::fill(nId, pMenu, rModuleIdentifier, rItemContainer, rDispatchProvider, nullptr, false);
}

void MenuPlan251::fill(sal_uInt16& nId, Menu* pMenu, const OUString& rModuleIdentifier,
                       const Rows& rItemContainer, const Provider& rDispatchProvider,
                       MenuPlan251* plan, bool frozen'''+s[j:]
    i = s.index('            if ( rItemContainer->getByIndex( n ) >>= aProps )', s.index('void MenuPlan251::fill('))
    j = s.index('                for (beans::PropertyValue const& rProp : aProps)',i)
    k = s.index('                if (!aCommandURL.isEmpty()', j)
    l = s.index('                if ( nType == css::ui::ItemType::DEFAULT )', k)
    if '::IsExperimental(' not in s[k:l] or 'OfferSafeMode::get()' not in s[k:l]:
        raise ValueError('review menu exclusions')
    s = s[:i]+'''            {
                bool bShow = true;
                bool bEnabled = true;
                if (frozen)
                {
                    bool separator = false;
                    if (!menuRead251(rItemContainer, n, aCommandURL, xIndexContainer,
                                     aLabel, nStyle, separator))
                        throw css::uno::RuntimeException(u"Invalid pending menu"_ustr);
                    if (separator)
                        nType = css::ui::ItemType::SEPARATOR_LINE;
                }
                else
                {
                    if (!(rItemContainer->getByIndex(n) >>= aProps))
                        continue;
'''+''.join(('    '+line if line.strip() else line) for line in s[j:k].splitlines(True))+'''                    if (!includeRow251(aCommandURL, rModuleIdentifier))
                        continue;
                }

'''+s[l:]
    s = once(s, '                        FillMenu( nId, pNewPopupMenu, aModuleIdentifier, xIndexContainer, xDispatchProvider );',
             '''                        if (!plan || !plan->reserve(nId, xIndexContainer, aModuleIdentifier, aCommandURL))
                            fill(nId, pNewPopupMenu, aModuleIdentifier, xIndexContainer,
                                 xDispatchProvider, nullptr, frozen);''')
    s = once(s, '        catch ( const IndexOutOfBoundsException& )\n        {\n            break;',
             '        catch ( const IndexOutOfBoundsException& )\n        {\n            if (frozen) throw;\n            break;')
    s = once(s, '        FillMenuWithConfiguration( nId, m_pVCLMenu, m_aModuleIdentifier, rItemContainer, m_xURLTransformer );',
             '''        MenuPlan251 plan251;
        MenuPlan251::configure(nId, m_pVCLMenu, m_aModuleIdentifier, rItemContainer,
                               m_xURLTransformer, m_bHasMenuBar && !m_bDeleteMenu ? &plan251 : nullptr);''')
    s = scope_policy(s)
    return once(s, '        FillMenuManager( m_pVCLMenu, xFrame, xDispatchProvider, m_aModuleIdentifier, false );',
                '        FillMenuManager( m_pVCLMenu, xFrame, xDispatchProvider, m_aModuleIdentifier, false, &plan251 );')


if __name__ == '__main__':
    root, before, out = map(Path, sys.argv[1:])
    inc = Path('uielement/menubarmanager.hxx')
    (out/inc).parent.mkdir(parents=True, exist_ok=True)
    (out/inc).write_text(header((root/'framework/inc'/inc).read_text()))
    (out/'menubarwrapper.cxx').write_text(wrapper((root/'framework/source/uielement/menubarwrapper.cxx').read_text()))
    (out/'menubarmanager251.cxx').write_text(manager(before.read_text()))
