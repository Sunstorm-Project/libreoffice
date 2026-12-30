# SPDX-License-Identifier: MPL-2.0
"""Read active module configuration without expanding unrelated factories."""
from pathlib import Path


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review factory access: '+old[:80])
    return text.replace(old, new)


def span(text, a, b):
    start = text.index(a)
    return text[start:text.index(b, start+len(a))]


# A private link between units in the same desktop. The public XNameAccess
# result, including the synthetic module identifier, remains unchanged.
signature = '''namespace framework {
SAL_DLLPRIVATE bool factoryField251(css::frame::XModuleManager2* manager,
    const OUString& module, const OUString& key, css::uno::Any& value, bool asMap = false);
SAL_DLLPRIVATE void factoryPair251(css::frame::XModuleManager2* manager,
    const OUString& module, const OUString& first, const OUString& second,
    css::uno::Any& a, css::uno::Any& b);
}
'''


# Share the lookup algorithm between both consumers without changing the
# class layout used by the separately compiled category service.
lookup = '''
#include <utility>
namespace framework {
template<typename Lock, typename Map>
static bool factoryFile251(Lock& guard, Map& files, css::frame::XModuleManager2* manager,
                           const OUString& name, const OUString& key, bool allowEmpty)
{
    if (files.find(name) != files.end())
        return true;
    // No external module provider under the consumer mutex. Exceptions
    // unwind an unlocked unique_lock. A concurrent successful insert wins.
    guard.unlock();
    css::uno::Any value;
    OUString file;
    bool found = manager->hasByName(name) && factoryField251(manager, name, key, value);
    if (found)
    {
        value >>= file;
        found = allowEmpty || !file.isEmpty();
    }
    guard.lock();
    if (found)
        files.emplace(name, std::move(file));
    return found || files.find(name) != files.end();
}
}
'''


def declare(s, files=False):
    marker = '#include <com/sun/star/frame/ModuleManager.hpp>\n'
    return once(s, marker, marker+signature+(lookup if files else ''))


def manager(s):
    pos = '    // XModuleManager\n'
    s = once(s, pos, '''    css::uno::Reference<css::container::XNameAccess> factory251(const OUString& sName);

'''+pos)
    method = 'css::uno::Any SAL_CALL ModuleManager::getByName(const OUString& sName)\n{'
    head = span(s, method, '    // convert it to seq< PropertyValue >')
    if head.count('m_xCFG->getByName(sName)') != 1:
        raise ValueError('review live factory lookup')
    s = once(s, head, '''css::uno::Reference<css::container::XNameAccess>
ModuleManager::factory251(const OUString& sName)
{''' + head[len(method):] + '''    return xModule;
}

''' + method + '''
    auto xModule = factory251(sName);
''')
    marker = 'extern "C" SAL_DLLPUBLIC_EXPORT css::uno::XInterface *'
    return once(s, marker, signature+'''
void framework::factoryPair251(css::frame::XModuleManager2* manager,
    const OUString& module, const OUString& first, const OUString& second,
    css::uno::Any& a, css::uno::Any& b)
{
    // Resolve the two fields from one live registration. An external
    // manager owns the descriptor and its duplicate-key ordering.
    if (auto* local = dynamic_cast<ModuleManager*>(manager))
    {
        auto row = local->factory251(module);
        a = row->hasByName(first) ? row->getByName(first) : css::uno::Any();
        b = row->hasByName(second) ? row->getByName(second) : css::uno::Any();
        return;
    }
    comphelper::SequenceAsHashMap properties(manager->getByName(module));
    a = properties.getValue(first);
    b = properties.getValue(second);
}

bool framework::factoryField251(css::frame::XModuleManager2* manager,
    const OUString& module, const OUString& key, css::uno::Any& value, bool asMap)
{
    if (auto* local = dynamic_cast<ModuleManager*>(manager))
    {
        auto row = local->factory251(module);
        value = row->hasByName(key) ? row->getByName(key) : css::uno::Any();
        return true;
    }

    // Other UNO implementations own their descriptor format. Preserve
    // map semantics for titles and the first matching row for UI files.
    const auto descriptor = manager->getByName(module);
    if (asMap)
    {
        value = comphelper::SequenceAsHashMap(descriptor).getValue(key);
        return true;
    }
    css::uno::Sequence<css::beans::PropertyValue> fields;
    if (!(descriptor >>= fields))
        return false;
    for (const auto& field : std::as_const(fields))
        if (field.Name == key)
        {
            value = field.Value;
            return true;
        }
    value.clear();
    return true;
}

''' + marker)


def title(s):
    s = declare(s)
    body = span(s, '        ::comphelper::SequenceAsHashMap lProps  = xModuleManager->getByName (sID);',
                '        // An UIname property')
    if body.count('OFFICEFACTORY_PROPNAME_ASCII_UINAME') != 1:
        raise ValueError('review title property')
    return once(s, body, '''        css::uno::Any value;
        factoryField251(xModuleManager.get(), sID, OFFICEFACTORY_PROPNAME_ASCII_UINAME, value, true);
        OUString sUIName;
        value >>= sUIName;

''')


def icon(s):
    s = declare(s)
    body = span(s, '        ::comphelper::SequenceAsHashMap lProps    = xModuleManager->getByName (rInfo.sID);',
                '        // Note: If we could retrieve')
    if body.count('OFFICEFACTORY_PROPNAME_ASCII_ICON') != 1 or 'INVALID_ICON_ID' not in body:
        raise ValueError('review icon property')
    return once(s, body, '''        css::uno::Any value;
        factoryField251(xModuleManager.get(), rInfo.sID, OFFICEFACTORY_PROPNAME_ASCII_ICON, value, true);
        if (!(value >>= rInfo.nIcon))
            rInfo.nIcon = INVALID_ICON_ID;

''')


def supplier(s):
    s = declare(s)
    body = span(s, '            Sequence< PropertyValue > lProps;\n',
                '        }\n        catch( const Exception& )')
    if 'ooSetupFactoryShortName' not in body or 'm_xModuleMgr->getByName(sModuleIdentifier)' not in body:
        raise ValueError('review module short name')
    return once(s, body, '''            Any value;
            if (framework::factoryField251(m_xModuleMgr.get(), sModuleIdentifier,
                                            u"ooSetupFactoryShortName"_ustr, value))
                value >>= sShort;
''')


def windows(s):
    anchor = '    ModuleToWindowStateFileMap                                m_aModuleToFileHashMap;'
    s = declare(s, files=True)
    s = once(s, anchor, '''    Reference<css::frame::XModuleManager2> m_xModules251;
''' + anchor)
    original = span(s, '    css::uno::Reference< css::frame::XModuleManager2 > xModuleManager =',
                    'WindowStateConfiguration::~WindowStateConfiguration()')
    if 'ooSetupFactoryWindowStateConfigRef' not in original or 'xModuleManager->getElementNames()' not in original:
        raise ValueError('review window state references')
    s = once(s, original, '''    m_xModules251 = ModuleManager::create(m_xContext);
}

''')
    call = ('framework::factoryFile251(g, m_aModuleToFileHashMap, m_xModules251.get(), '
            '@name, u"ooSetupFactoryWindowStateConfigRef"_ustr, false)')
    before = span(s, '    ModuleToWindowStateFileMap::const_iterator pIter = m_aModuleToFileHashMap.find( aModuleIdentifier );',
                  '\n}\n')
    if before.count('new ConfigurationAccess_WindowState(') != 1 or 'throw NoSuchElementException();' not in before:
        raise ValueError('review window state construction')
    s = once(s, before, '''    if (!@resolve)
        throw NoSuchElementException();
    const OUString file = m_aModuleToFileHashMap.at(aModuleIdentifier);
    auto pos = m_aModuleToWindowStateHashMap.find(file);
    if (pos != m_aModuleToWindowStateHashMap.end())
        return Any(pos->second);
    Reference<XNameAccess> resource = new ConfigurationAccess_WindowState(file, m_xContext);
    m_aModuleToWindowStateHashMap.emplace(file, resource);
    return Any(resource);'''.replace('@resolve', call.replace('@name', 'aModuleIdentifier')))
    end = '    return comphelper::mapKeysToSequence( m_aModuleToFileHashMap );'
    s = once(s, end, '''    g.unlock();
    Sequence<OUString> names;
    try
    {
        names = m_xModules251->getElementNames();
    }
    catch (const css::uno::RuntimeException&)
    {
        // Keep successfully resolved modules available.
    }
    g.lock();
    for (const auto& name : std::as_const(names))
        @resolve;
'''.replace('@resolve', call.replace('@name', 'name')) + end)
    return once(s, '''    ModuleToWindowStateFileMap::const_iterator pIter = m_aModuleToFileHashMap.find( aName );
    return ( pIter != m_aModuleToFileHashMap.end() );''',
                '    return '+call.replace('@name', 'aName')+';')



def commands(s):
    s = declare(s, files=True)
    ctor = 'UICommandDescription::UICommandDescription(const Reference< XComponentContext >& rxContext)'
    init = span(s, ctor, '\n}\n')
    if 'impl_fillElements("ooSetupFactoryCommandConfigRef");' not in init:
        raise ValueError('review generic command initialization')
    s = once(s, init, init[:init.index('    SvtSysLocale')]+'''    impl_fillElements("ooSetupFactoryCommandConfigRef");''')
    body = span(s, 'void UICommandDescription::impl_fillElements(', '// XElementAccess')
    if body.count('m_xModuleManager->getElementNames()') != 1 or 'aName.startsWith( m_aPrivateResourceURL )' not in body:
        raise ValueError('review UI description consumers')
    return once(s, body, '''void UICommandDescription::impl_fillElements(const char*)
{
    // The category subclass calls this after installing its generic entry.
    m_xModuleManager.set(ModuleManager::create(m_xContext));
}

Any SAL_CALL UICommandDescription::getByName( const OUString& aName )
{
    SvtSysLocale aSysLocale;
    const LanguageTag& rCurrentLanguage = aSysLocale.GetUILanguageTag();
    std::unique_lock g(m_aMutex);
    if (!@resolve)
    {
        if (!m_aPrivateResourceURL.isEmpty() && aName.startsWith(m_aPrivateResourceURL))
        {
            ensureGenericUICommandsForLanguage(rCurrentLanguage);
            return m_xGenericUICommands[rCurrentLanguage]->getByName(aName);
        }
        throw NoSuchElementException();
    }

    const auto& file = m_aModuleToCommandFileMap.at(aName);
    auto& commands = m_aUICommandsHashMap[rCurrentLanguage];
    auto entry = commands.find(file);
    if (entry != commands.end())
        return Any(entry->second);
    ensureGenericUICommandsForLanguage(rCurrentLanguage);
    Reference<XNameAccess> resource = m_xGenericUICommands[rCurrentLanguage];
    if (file != u"GenericCommands"_ustr || m_aPrivateResourceURL.isEmpty())
        resource = new ConfigurationAccess_UICommand(file, resource, m_xContext);
    commands.emplace(file, resource);
    return Any(resource);
}

Sequence< OUString > SAL_CALL UICommandDescription::getElementNames()
{
    const auto names = m_xModuleManager->getElementNames();
    std::unique_lock g(m_aMutex);
    for (const auto& aName : names)
        @resolve;
    return comphelper::mapKeysToSequence( m_aModuleToCommandFileMap );
}

sal_Bool SAL_CALL UICommandDescription::hasByName( const OUString& aName )
{
    std::unique_lock g(m_aMutex);
    return @resolve;
}

'''.replace('@resolve', '''factoryFile251(g, m_aModuleToCommandFileMap, m_xModuleManager.get(), aName,
            m_aPrivateResourceURL.isEmpty() ? u"ooSetupFactoryCmdCategoryConfigRef"_ustr
                                            : u"ooSetupFactoryCommandConfigRef"_ustr, true)'''))


edits = {'framework/source/services/modulemanager': manager,
         'framework/source/fwe/helper/titlehelper': title,
         'framework/source/helper/titlebarupdate': icon,
         'framework/source/uiconfiguration/windowstateconfiguration': windows,
         'framework/source/uiconfiguration/moduleuicfgsupplier': supplier}


def apply(src, changed):
    for stem, edit in edits.items():
        path = Path(stem+'.cxx')
        target = changed/path
        if edit is supplier:
            # Apply after ui-storage251, which owns the supplier lifetime.
            target.write_text(edit(target.read_text()))
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('x') as stream:
                stream.write(edit((src/path).read_text()))
