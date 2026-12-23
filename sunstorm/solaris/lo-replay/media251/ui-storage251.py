# SPDX-License-Identifier: MPL-2.0
"""Resolve module managers and named UI storage only for requested controls."""
from pathlib import Path
from textwrap import dedent, indent


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError('review framework UI configuration: '+old[:80])
    return s.replace(old, new)


def block(s, start, end):
    a = s.index(start)
    return s[a:s.index(end, a)]


def supplier(s):
    # ModuleManager::getByName already does the live factory lookup. Keep the
    # original property conversion, missing-name exception and supplier lock.
    old = block(s, '    try\n    {\n        // Retrieve known modules', '\n}\n')
    if 'xNameAccess->getElementNames()' not in old or 'catch(...)' not in old:
        raise ValueError('review module discovery')
    s = once(s, old+'\n', '')
    s = once(s, '''    if ( pIter == m_aModuleToModuleUICfgMgrMap.end() )
        throw NoSuchElementException();
//TODO_AS    impl_initStorages();

    // Create instance on demand
    if ( !pIter->second.is() )''', '''    if ( pIter != m_aModuleToModuleUICfgMgrMap.end() )
        return pIter->second;
    if ( !m_xModuleMgr.is() )
        throw NoSuchElementException();

    // Cache only after successful creation.''')
    return once(s, '''        pIter->second = css::ui::ModuleUIConfigurationManager::createDefault(m_xContext, sShort, sModuleIdentifier);
    }

    return pIter->second;''', '''        auto manager = css::ui::ModuleUIConfigurationManager::createDefault(m_xContext, sShort, sModuleIdentifier);
        if (manager.is())
            m_aModuleToModuleUICfgMgrMap.emplace(sModuleIdentifier, Reference< XModuleUIConfigurationManager2 >(manager));
        return manager;
    }''')


def before_reset(s, kind):
    start = 'void SAL_CALL '+kind+'::reset()'
    # Resolve everything before the first deletion, including unopened folders.
    loop = '        for ( int i = 1; i < css::ui::UIElementType::COUNT; i++ )'
    prefix = block(s, start, loop)
    return once(s, prefix, prefix+'''        for (sal_Int16 i = 1; i < css::ui::UIElementType::COUNT; ++i)
            ensureStorage251(i);

''')


def module(s):
    s = once(s, '    void            impl_Initialize();', '''    OUString m_aShortName251;
    void connectType251(sal_Int16 i);
    void ensureStorage251(sal_Int16 i);''')
    # Keep the menu connection for the shared parent, commit and mode queries.
    ctor = block(s, 'ModuleUIConfigurationManager::ModuleUIConfigurationManager(', '// XComponent')
    loop = block(ctor, '    for ( int i = 1;', '    // initialize root storages')
    types = block(loop, '        OUString aResourceType;', '        if ( !aResourceType.isEmpty() )')
    if types.count('RESOURCETYPE_') != 4 or loop.count('connectToResource(') != 1:
        raise ValueError('review preset types')
    s = once(s, loop, '''    m_aShortName251 = std::move(aModuleShortName);
    connectType251(css::ui::UIElementType::MENUBAR);

''')
    s = once(s, '\n    impl_Initialize();\n', '')
    old = block(s, 'void ModuleUIConfigurationManager::impl_Initialize()', 'ModuleUIConfigurationManager::ModuleUIConfigurationManager(')
    user = block(old, '            Reference< XStorage > xElementTypeStorage;', '            m_aUIElements[LAYER_USERDEFINED]')
    shared = block(old, '        Reference< XStorage > xElementTypeStorage;\n        try', '        m_aUIElements[LAYER_DEFAULT]')
    s = once(s, old, '''void ModuleUIConfigurationManager::connectType251(sal_Int16 i)
{
    if (m_pStorageHandler[i])
        return;
'''+indent(dedent(types), '    ')+'''    if (aResourceType.isEmpty())
        return;

    std::unique_ptr<PresetHandler> handler(new PresetHandler(m_xContext));
    handler->connectToResource(PresetHandler::E_MODULES, aResourceType, m_aShortName251,
                               css::uno::Reference<css::embed::XStorage>());
    m_pStorageHandler[i] = std::move(handler);
}

void ModuleUIConfigurationManager::ensureStorage251(sal_Int16 i)
{
    // UNKNOWN (zero) is also visited by getUIElementsInfo. Publish the
    // type last so unexpected failures can be retried under the Solar mutex.
    auto& defaults = m_aUIElements[LAYER_DEFAULT][i];
    if (defaults.nElementType == i)
        return;
    connectType251(i);
    auto& user = m_aUIElements[LAYER_USERDEFINED][i];
    if (m_xUserConfigStorage.is())
    {
'''+indent(dedent(user), '        ')+'''        user.xStorage = std::move(xElementTypeStorage);
    }
    if (m_xDefaultConfigStorage.is())
    {
        Reference<XNameAccess> xNameAccess(m_xDefaultConfigStorage, UNO_QUERY_THROW);
'''+shared+'''        defaults.xStorage = std::move(xElementTypeStorage);
    }
    user.nElementType = defaults.nElementType = i;
}

''')
    s = once(s, '''    if ( rElementTypeData.bLoaded )
        return;''', '''    if ( rElementTypeData.bLoaded )
        return;
    ensureStorage251(nElementType);''')
    # A user override suffices for a single lookup. getUIElementsInfo still
    # enumerates both layers, and reset/reload can still read default settings.
    line = '    impl_preloadUIElementTypeList( LAYER_DEFAULT, nElementType );\n'
    s = once(s, line+'\n    // first try to look', '\n    // first try to look')
    anchor = '    // Not successful, we have to look into our default vector/unordered_map combination\n'
    s = once(s, anchor, anchor+line)
    return before_reset(s, 'ModuleUIConfigurationManager')


def document(s):
    # Keep bLoaded independent. setStorage may rebind already loaded settings
    # on Save As. Never keep a reference to the previous backing storage.
    s = once(s, '    void            impl_Initialize();', '    void ensureStorage251(sal_Int16 i);')
    s = once(s, '        bool                                                              bShouldReloadRWOnStore;',
             '        bool                                                              bShouldReloadRWOnStore;\n        bool bPending251 = false;')
    old = block(s, 'void UIConfigurationManager::impl_Initialize()', 'UIConfigurationManager::UIConfigurationManager(')
    opened = block(old, '            Reference< XStorage > xElementTypeStorage;', '            m_aUIElements[i].nElementType')
    if opened.count('catch (') != 5 or old.count('.xStorage =') != 2:
        raise ValueError('review document storage handling')
    s = once(s, old, '''void UIConfigurationManager::ensureStorage251(sal_Int16 i)
{
    auto& entry = m_aUIElements[i];
    if (!entry.bPending251)
        return;
'''+indent(dedent(opened), '    ')+'''    entry.xStorage = std::move(xElementTypeStorage);
    entry.bPending251 = false;
}

''')
    s = once(s, '    impl_Initialize();', '''    for (sal_Int16 i = 1; i < css::ui::UIElementType::COUNT; ++i)
    {
        auto& entry = m_aUIElements[i];
        entry.xStorage.clear();
        entry.bPending251 = m_xDocConfigStorage.is();
        if (entry.bPending251)
        {
            entry.nElementType = i;
            entry.bModified = false;
            entry.bShouldReloadRWOnStore = !m_bReadOnly;
        }
    }''')
    s = once(s, '    if ( !rElementTypeData.bLoaded )',
             '    ensureStorage251(nElementType);\n    if ( !rElementTypeData.bLoaded )')
    return before_reset(s, 'UIConfigurationManager')


def preset(s):
    # Only document paths use this buffer, for a single unmodified view.
    s = once(s, '    OUStringBuffer sRelPathBuf(1024);\n', '')
    return once(s, '''            sRelPathBuf.append(sResource);
            sRelPathUser  = sRelPathBuf.makeStringAndClear();''',
                '            sRelPathUser = OUString(sResource);')


edits = {'uiconfiguration/moduleuicfgsupplier': supplier,
         'uiconfiguration/moduleuiconfigurationmanager': module,
         'uiconfiguration/uiconfigurationmanager': document,
         'accelerators/presethandler': preset}


def apply(src, out):
    for name, edit in edits.items():
        path = Path('framework/source')/(name+'.cxx')
        text = edit((src/path).read_text())
        target = out/path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('x') as stream:
            stream.write(text)
