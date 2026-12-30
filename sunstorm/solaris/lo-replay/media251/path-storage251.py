"""Compact the two sides of the office path service in an isolated source tree."""
from pathlib import Path
import sys
import runpy

options = Path('unotools/source/config/pathoptions.cxx')
settings = Path('framework/source/services/pathsettings.cxx')
loadenv = Path('framework/source/loadenv/loadenv.cxx')


def splice(s, start, end, body):
    if s.count(start) != 1:
        raise ValueError(start)
    i = s.index(start)
    return s[:i] + body + s[s.index(end, i+len(start)):]


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError(old)
    return s.replace(old, new)


def compact_options(s):
    s = splice(s, 'typedef std::unordered_map<OUString, sal_Int32> NameToHandleMap;',
               '// class SvtPathOptions_Impl', '')
    s = splice(s, '        Reference< XFastPropertySet >       m_xPathSettings;',
               '        OUString                            m_aEmptyString;', '''
        Reference<XPathSettings> m_xPathSettings;
        mutable Reference<XStringSubstitution> m_xSubstVariables;
        mutable std::mutex m_substMutex251;

        XPathSettings* settings251()
        {
            // Both callers already own m_aMutex.
            if (!m_xPathSettings.is())
                m_xPathSettings = thePathSettings::get(comphelper::getProcessComponentContext());
            return m_xPathSettings.get();
        }

        XStringSubstitution* substitution251() const
        {
            // Do not take the path lock here. A settings listener may
            // request substitution while the path setter holds that lock.
            std::lock_guard guard(m_substMutex251);
            if (!m_xSubstVariables.is())
                m_xSubstVariables = PathSubstitution::create(comphelper::getProcessComponentContext());
            return m_xSubstVariables.get();
        }

''')
    s = once(s, '#include <com/sun/star/beans/XFastPropertySet.hpp>',
             '#include <com/sun/star/beans/UnknownPropertyException.hpp>')
    s = once(s, '#include <set>', '#include <array>\n#include <mutex>')
    s = once(s, '// Supported variables by the old SvtPathOptions implementation', '''
// The enum and spelling table have different orders. Index the spellings
// at compile time. Never cache a handle across a path set rebuild.
static constexpr auto pathIndex251 = [] {
    std::array<unsigned char, static_cast<size_t>(SvtPathOptions::Paths::LAST)> table{};
    static_assert(std::size(aPropNames) == table.size() && table.size() <= 255);
    for (size_t i = 0; i < table.size(); ++i)
        table[static_cast<size_t>(aPropNames[i].ePath)] = i;
    return table;
}();
static_assert([] {
    for (size_t i = 0; i < pathIndex251.size(); ++i)
        if (static_cast<size_t>(aPropNames[pathIndex251[i]].ePath) != i)
            return false;
    return true;
}());

static const OUString& pathName251(SvtPathOptions::Paths key)
{
    if (static_cast<size_t>(key) >= pathIndex251.size())
        throw UnknownPropertyException();
    return aPropNames[pathIndex251[static_cast<size_t>(key)]].aPropName;
}

// Supported variables by the old SvtPathOptions implementation''')
    s = splice(s, '        VarNameSet::const_iterator pIter', '        nPosition += nLength;',
               '''        for (auto const& item : aVarNameAttribute)
            if (item.aVarName == aSubString)
            {
                bConvertLocal = true;
                break;
            }

''')
    s = splice(s, 'SvtPathOptions_Impl::SvtPathOptions_Impl()\n{',
               '// class SvtPathOptions ----', 'SvtPathOptions_Impl::SvtPathOptions_Impl() = default;\n\n')
    s = once(s, '        sal_Int32   nHandle = m_aMapEnumToPropHandle[ePath];\n', '')
    s = once(s, 'm_xPathSettings->getFastPropertyValue( nHandle )',
             'settings251()->getPropertyValue(pathName251(ePath))')
    s = once(s, 'm_xPathSettings->setFastPropertyValue( m_aMapEnumToPropHandle[ePath], a )',
             'settings251()->setPropertyValue(pathName251(ePath), a)')
    s = once(s, 'm_xMacroExpander->expandMacros(',
             'theMacroExpander::get(comphelper::getProcessComponentContext())->expandMacros(')
    for method in ('substituteVariables', 'reSubstituteVariables'):
        s = once(s, 'm_xSubstVariables->'+method, 'substitution251()->'+method)
    for token in ('VarNameSet', 'NameToHandleMap', 'm_aSystemPathVarNames'):
        if token in s:
            raise ValueError(token)
    # Keep GCC's two published weak template instantiations. This private
    # translation-unit anchor has no callers and is discarded by section GC.
    return s + '''
[[gnu::used]] static void sstPathTemplateExports(
    std::unordered_map<OUString, sal_Int32>& names,
    std::unordered_map<SvtPathOptions::Paths, sal_Int32>& handles,
    const OUString& name, SvtPathOptions::Paths key)
{
    auto it = names.find(name);
    if (it != names.end())
        handles.emplace(key, it->second);
}
'''


def demand_substitution(s):
    # Only forward substitution is an identity without a variable introducer.
    # The reverse operation must still inspect literal URLs on writes.
    s = splice(s, '    static void impl_subst(std::vector<OUString>& lVals',
               '    void impl_subst(std::unique_lock<std::mutex>& g,', '''    void expand251(std::unique_lock<std::mutex>& g, std::vector<OUString>& values);

''')
    for name in ('lOldVals', 'lList'):
        s = once(s, f'impl_subst({name}, fa_getSubstitution(g), false);',
                 f'expand251(g, {name});')
    return splice(s, 'void PathSettings::impl_subst(std::vector<OUString>& lVals',
                  '// static\nOUString PathSettings::impl_convertPath2OldStyle', '''
void PathSettings::expand251(std::unique_lock<std::mutex>& g, std::vector<OUString>& values)
{
    css::uno::Reference<css::util::XStringSubstitution> service;
    for (auto& value : values)
    {
        if (value.indexOf("$(") == -1)
            continue;
        if (!service.is())
            service = fa_getSubstitution(g);
        value = service->substituteVariables(value, false);
    }
}

void PathSettings::impl_subst(std::unique_lock<std::mutex>& g,
                              PathSettings::PathInfo& path, bool reverse)
{
    if (reverse)
    {
        auto service = fa_getSubstitution(g);
        for (auto& value : path.lInternalPaths)
            value = service->reSubstituteVariables(value);
        for (auto& value : path.lUserPaths)
            value = service->reSubstituteVariables(value);
        path.sWritePath = service->reSubstituteVariables(path.sWritePath);
        return;
    }
    expand251(g, path.lInternalPaths);
    expand251(g, path.lUserPaths);
    if (path.sWritePath.indexOf("$(") != -1)
        path.sWritePath = fa_getSubstitution(g)->substituteVariables(path.sWritePath, false);
}

''')


def demand_values(s):
    # A missing optional legacy tree can throw while the service mutex is
    # released. Restore ownership before normal exception handling resumes.
    for factory in ('fa_getCfgOld', 'fa_getSubstitution', 'fa_getCfgNew'):
        pos = s.index('PathSettings::'+factory+'(')
        start = s.index('        g.unlock();\n', pos)
        end = s.index('        g.lock();', start)
        call = s[start+len('        g.unlock();\n'):end].strip('\n')
        if '}' in call:
            raise ValueError(factory)
        s = s[:start] + '''        g.unlock();
        try
        {
''' + '\n'.join('    '+line if line else line for line in call.splitlines()) + '''
        }
        catch (...)
        {
            g.lock();
            throw;
        }
''' + s[end:]
    # Keep raw values for change listeners, including multi-property listeners
    # registered directly in OPropertyImplHelper. Do not resolve at enumeration.
    s = once(s, '                , bIsReadonly   (false)\n', '')
    s = splice(s, '            /// simple handling of finalized/mandatory states', '    };',
               '''            bool pending251 = false;
            bool unopened251 = false;
''')
    s = once(s, '    PathSettings::PathHash m_lPaths;', '''    PathSettings::PathHash m_lPaths;
    sal_uInt64 revision251 = 0;
    void resolve251(std::unique_lock<std::mutex>&, PathInfo&);
    PathInfo* lookup251(std::unique_lock<std::mutex>&, OUString);''')
    s = splice(s, '        aPath.sPathName = sPath;', '    catch(const css::uno::RuntimeException&)',
               '''        aPath.sPathName = sPath;
        aPath.pending251 = true;
    }
''')
    begin = s.index('    try\n    {\n        // migration of old user defined values')
    end = s.index('    PathSettings::PathHash::iterator pPath = m_lPaths.find(sPath);', begin)
    migration = s[begin:end].replace('impl_readOldFormat(g, sPath)', 'impl_readOldFormat(g, aPath.sPathName)')
    s = s[:begin] + '''    if (bNotifyListener)
    {
        // A listener can observe both sides even before the first named read.
        lookup251(g, sPath);
        if (eOp != E_REMOVED)
            resolve251(g, aPath);
    }

''' + s[end:]
    # fire() can unlock between property groups. Give the entire notification
    # a stable old value and erase by key after any reentrant callback.
    s = splice(s, '    PathSettings::PathInfo* pPathOld = nullptr;',
               '    PathSettings::EChangeOp eOp', '')
    s = splice(s, '    PathSettings::PathHash::iterator pPath = m_lPaths.find(sPath);',
               '    return eOp;', '''    auto current = m_lPaths.find(sPath);
    const bool exists = current != m_lPaths.end();
    if (eOp == E_UNDEFINED)
        eOp = exists ? E_CHANGED : E_ADDED;
    if (bNotifyListener && (exists || eOp != E_REMOVED))
    {
        PathInfo previous;
        if (exists)
            previous = current->second;
        impl_notifyPropListener(g, sPath, exists ? &previous : nullptr,
                                eOp == E_REMOVED ? nullptr : &aPath);
    }
    if (eOp == E_REMOVED)
        m_lPaths.erase(sPath);
    else
        m_lPaths[sPath] = std::move(aPath);
    ++revision251;
''')
    mark = 'PathSettings::EChangeOp PathSettings::impl_updatePath('
    s = once(s, mark, '''void PathSettings::resolve251(std::unique_lock<std::mutex>& g, PathInfo& aPath)
{
    impl_subst(g, aPath, false);
''' + migration + '''    aPath.pending251 = false;
}

PathSettings::PathInfo* PathSettings::lookup251(std::unique_lock<std::mutex>& g, OUString name)
{
    // Both service factories can release the mutex. Never carry a borrowed
    // name, iterator or partially expanded cache entry across that boundary.
    for (;;)
    {
        auto it = m_lPaths.find(name);
        if (it == m_lPaths.end())
            return nullptr;
        if (!it->second.pending251)
            return &it->second;
        const auto revision = revision251;
        auto value = it->second;
        resolve251(g, value);
        if (revision != revision251)
            continue;
        auto& current = m_lPaths.at(name);
        if (current.pending251)
        {
            current = std::move(value);
            if (std::getenv("SST251_UI_TRACE"))
                std::fprintf(stderr, "paths251 resolved\\n");
        }
        return &current;
    }
}

''' + mark)
    s = splice(s, '        auto found = m_lPaths.find(name);', '    }\n    // Resolve generated names',
               '''        auto path = lookup251(g, name);
        if (!path)
            throw css::beans::UnknownPropertyException(name);
        return css::uno::Any(impl_convertPath2OldStyle(*path));
''')
    s = once(s, '    *pOrgPath = std::move(aChangePath);', '''    auto current = m_lPaths.find(aChangePath.sPathName);
    if (current == m_lPaths.end())
        throw css::container::NoSuchElementException();
    current->second = std::move(aChangePath);
    ++revision251;''')
    s = splice(s, 'OUString impl_extractBaseFromPropName(',
               'bool PathSettings::convertFastPropertyValue(', '''PathSettings::PathInfo* PathSettings::impl_getPathAccess(std::unique_lock<std::mutex>& g, sal_Int32 nHandle)
{
    if (nHandle < 0 || nHandle / IDGROUP_COUNT >= m_pathNames.getLength())
        return nullptr;
    return lookup251(g, m_pathNames.getConstArray()[nHandle / IDGROUP_COUNT]);
}

const PathSettings::PathInfo* PathSettings::impl_getPathAccessConst(std::unique_lock<std::mutex>& g, sal_Int32 nHandle) const
{
    // The UNO getter is logically const. Cache fills use the same lock as writes.
    return const_cast<PathSettings*>(this)->impl_getPathAccess(g, nHandle);
}

''')
    return s


def demand_directories(s, helper):
    # The path provider is the sole instantiation of this exact interface
    # list. Keep its original type and inline linkage for the SPARC ABI.
    start = helper.index('    void SAL_CALL addPropertiesChangeListener(')
    end = helper.index('\n    }', start)
    body = helper[helper.index('\n    {', start):end]
    if body != '''
    {
        std::unique_lock aGuard(this->m_aMutex);
        m_aPropertiesChangeListeners.addInterface(aGuard, Listener);''':
        raise ValueError('review property listener registration')
    signature = '''template<> inline void SAL_CALL PathSettings_BASE::addPropertiesChangeListener(
    const css::uno::Sequence<OUString>&,
    const css::uno::Reference<css::beans::XPropertiesChangeListener>& Listener)'''
    s = once(s, 'class PathSettings : public PathSettings_BASE',
             '}\n\n' + signature + ';\n\nnamespace {\nclass PathSettings : public PathSettings_BASE')
    s = once(s, '    explicit PathSettings(', '''    void observe251(std::unique_lock<std::mutex>&);
    void SAL_CALL addPropertyChangeListener(
        const OUString& name,
        const css::uno::Reference<css::beans::XPropertyChangeListener>& listener) override
    {
        {
            std::unique_lock g(m_aMutex);
            observe251(g);
        }
        PathSettings_BASE::addPropertyChangeListener(name, listener);
    }

    explicit PathSettings(''')
    mark = 'PathSettings::PathSettings('
    s = once(s, mark, '''}

''' + signature + '''
{
    std::unique_lock g(this->m_aMutex);
    static_cast<PathSettings*>(this)->observe251(g);
    m_aPropertiesChangeListeners.addInterface(g, Listener);
}

namespace {
''' + mark)
    s = once(s, '    sal_uInt64 revision251 = 0;', '''    sal_uInt64 revision251 = 0;
    bool observing251 = false;''')
    # getElementNames already supplied every initial key. A later event
    # can mean removal, so check existence on that path only.
    s = once(s, '''        sal_Int32 c = lPaths.getLength();
        for (sal_Int32 i = 0; i < c; ++i)
        {
            const OUString& sPath = lPaths[i];
            impl_updatePath(g, sPath, false);
        }
''', '''        // The initial snapshot contains names only. Construct entries
        // in place, in the original order, without the change path's
        // second hash lookup, temporary vectors or notification code.
        // Reinitialization and reentrant registration need full updates.
        if (!observing251 && m_lPaths.empty())
        {
            for (auto const& name : std::as_const(lPaths))
            {
                auto& entry = m_lPaths[name];
                entry.sPathName = name;
                entry.unopened251 = true;
                entry.pending251 = true;
                ++revision251;
            }
        }
        else
        {
            for (auto const& name : std::as_const(lPaths))
                impl_updatePath(g, name, false);
        }
''')
    s = splice(s, '    // analyze finalized/mandatory states', '    return aPathVal;', '')
    s = once(s, '    // read internal path list', '''    if (std::getenv("SST251_UI_TRACE"))
        std::fprintf(stderr, "paths251 directory read\\n");
    // read internal path list''')
    s = once(s, '        aPath = impl_readNewFormat(g, sPath);', '''        if (observing251)
            aPath = impl_readNewFormat(g, sPath);
        else
        {
            const bool changed = bNotifyListener;
            bNotifyListener = false;
            if (changed && !fa_getCfgNew(g)->hasByName(sPath))
                eOp = E_REMOVED;
            aPath.unopened251 = true;
        }''')
    mark = 'void PathSettings::resolve251('
    s = once(s, mark, '''// Listeners can request both sides of a future change. Capture raw
// directories before registering the first observer, without forcing
// substitution or migration. A configuration reconnect can drop the lock.
void PathSettings::observe251(std::unique_lock<std::mutex>& g)
{
    while (!observing251)
    {
        const auto revision = revision251;
        for (auto& entry : m_lPaths)
        {
            if (!entry.second.unopened251)
                continue;
            OUString name = entry.first;
            auto value = impl_readNewFormat(g, name);
            if (revision != revision251)
                break;
            value.sPathName = name;
            value.pending251 = true;
            entry.second = std::move(value);
        }
        if (revision == revision251)
            observing251 = true;
    }
}

''' + mark)
    return once(s, '        auto value = it->second;\n        resolve251(g, value);', '''        auto value = it->second;
        if (value.unopened251)
        {
            value = impl_readNewFormat(g, name);
            if (revision != revision251)
                continue;
            value.sPathName = name;
        }
        resolve251(g, value);''')


def compact_settings(s, src):
    s = demand_substitution(s)
    s = splice(s, '    css::uno::Sequence< css::beans::Property > m_lPropDesc;', '\n',
               '    css::uno::Sequence<OUString> m_pathNames;')
    s = splice(s, '    OUString sInternalProp = OUString::Concat(sPath)', '    return lIDs;',
               '''    // Descriptors are emitted in fixed consecutive groups. New paths
    // retain the original default IDs until the descriptor rebuild.
    css::uno::Sequence<sal_Int32> lIDs{ IDGROUP_OLDSTYLE, IDGROUP_INTERNAL_PATHS,
                                       IDGROUP_USER_PATHS, IDGROUP_WRITE_PATH };
    auto ids = lIDs.getArray();
    auto names = m_pathNames.getConstArray();
    for (sal_Int32 i = 0; i < m_pathNames.getLength(); ++i)
        if (names[i] == sPath)
        {
            for (sal_Int32 j = 0; j < IDGROUP_COUNT; ++j)
                ids[j] += i * IDGROUP_COUNT;
            break;
        }
''')
    s = s.replace('m_lPropDesc.getLength()-1', 'm_pathNames.getLength()*IDGROUP_COUNT-1')
    s = once(s, '#include <string_view>', '#include <string_view>\n#include <cstdlib>\n#include <cstdio>')
    s = once(s, '    std::unique_ptr<::cppu::OPropertyArrayHelper> m_pPropHelp;', """
    // Some UNO property operations ask for the helper before taking
    // m_aMutex. Protect only this immutable snapshot with a separate
    // lock. Never enter the path provider while holding it.
    std::mutex m_infoMutex251;
    sal_uInt64 infoRevision251 = 0;
    static bool readOnly251(const css::uno::Reference<css::container::XNameAccess>&,
                            const OUString&);
    std::unique_ptr<::cppu::OPropertyArrayHelper> m_pPropHelp;
""")
    # Both the path mutex and the descriptor mutex protect writes
    # to the provider. Do not release a provider under the descriptor lock.
    s = once(s, '    m_xCfgNew.clear();\n    m_xCfgNewListener.clear();\n\n    m_pPropHelp.reset();', '''    m_xCfgNewListener.clear();
    decltype(m_xCfgNew) old;
    {
        std::lock_guard info(m_infoMutex251);
        old = std::move(m_xCfgNew);
        ++infoRevision251;
        m_pPropHelp.reset();
    }''')
    s = once(s, '    if (aSource.Source == m_xCfgNew)\n        m_xCfgNew.clear();', '''    if (aSource.Source == m_xCfgNew)
    {
        decltype(m_xCfgNew) old;
        {
            std::lock_guard info(m_infoMutex251);
            old = std::move(m_xCfgNew);
            ++infoRevision251;
        }
    }''')
    s = once(s, '        m_xCfgNew = xCfg;', '''        {
            decltype(m_xCfgNew) old;
            std::lock_guard info(m_infoMutex251);
            old = std::move(m_xCfgNew);
            m_xCfgNew = xCfg;
            ++infoRevision251;
        }''')
    # The public base-name getter already holds the key. It needs neither
    # a sorted property list nor a round trip through a transient handle.
    s = once(s, '    explicit PathSettings(', """    css::uno::Any SAL_CALL getPropertyValue(OUString const& name) override;

    explicit PathSettings(""")
    s = splice(s, '    sal_Int32 c = static_cast<sal_Int32>(m_lPaths.size());',
               '        css::beans::Property*   pProp = nullptr;', """
    const sal_Int32 count = static_cast<sal_Int32>(m_lPaths.size());
    css::uno::Sequence<OUString> names(count);
    auto base = names.getArray();
    for (auto const& path : m_lPaths)
    {
        *base++ = path.second.sPathName;
    }
    std::lock_guard info(m_infoMutex251);
    m_pathNames = std::move(names);
    ++infoRevision251;
    if (std::getenv("SST251_UI_TRACE"))
        std::fprintf(stderr, "paths251 snapshot %ld\\n", static_cast<long>(count));
    m_pPropHelp.reset();
}

css::uno::Any SAL_CALL PathSettings::getPropertyValue(OUString const& name)
{
    std::unique_lock g(m_aMutex);
    // Plain names have no suffix ambiguity.
    if (name.indexOf('_') == -1)
    {
        auto found = m_lPaths.find(name);
        if (found == m_lPaths.end())
            throw css::beans::UnknownPropertyException(name);
        return css::uno::Any(impl_convertPath2OldStyle(found->second));
    }
    // Resolve generated names from the current ordered snapshot. A
    // custom path can itself be named e.g. Work_user. Only a collision
    // requires UNO's sorted descriptor resolution. Never retain the
    // snapshot across a call that can release m_aMutex.
    const std::u16string_view key(name);
    const size_t split = key.rfind(u'_');
    const auto suffix = key.substr(split);
    const sal_Int32 group = suffix == POSTFIX_INTERNAL_PATHS ? IDGROUP_INTERNAL_PATHS
        : suffix == POSTFIX_USER_PATHS ? IDGROUP_USER_PATHS
        : suffix == POSTFIX_WRITE_PATH ? IDGROUP_WRITE_PATH : IDGROUP_OLDSTYLE;
    sal_Int32 handle = -1;
    for (sal_Int32 pos = 0; pos < m_pathNames.getLength(); ++pos)
    {
        const auto& base = m_pathNames.getConstArray()[pos];
        sal_Int32 offset;
        if (base == name)
            offset = IDGROUP_OLDSTYLE;
        else if (group != IDGROUP_OLDSTYLE && key.substr(0, split) == base)
            offset = group;
        else
            continue;
        if (handle != -1)
            return getPropertyValueImpl(g, name);
        handle = pos * IDGROUP_COUNT + offset;
    }
    if (handle == -1)
        throw css::beans::UnknownPropertyException(name);
    return impl_getPathValue(g, handle);
}

bool PathSettings::readOnly251(
    const css::uno::Reference<css::container::XNameAccess>& config, const OUString& name)
{
    css::uno::Reference<css::beans::XProperty> property(config->getByName(name), css::uno::UNO_QUERY);
    return property.is() &&
        (property->getAsProperty().Attributes & css::beans::PropertyAttribute::READONLY) != 0;
}

::cppu::IPropertyArrayHelper& PathSettings::getInfoHelper()
{
    std::unique_lock info(m_infoMutex251);
    while (!m_pPropHelp)
    {
        // Callers can already own m_aMutex. Snapshot by value, then call
        // the provider without holding the descriptor lock.
        const auto revision = infoRevision251;
        const auto names = m_pathNames;
        const auto config = m_xCfgNew;
        info.unlock();
        const sal_Int32 count = names.getLength();
        css::uno::Sequence<css::beans::Property> descriptors(count*IDGROUP_COUNT);
        auto plPropDesc = descriptors.getArray();
        sal_Int32 i = 0;
        try
        {
            if (count && !config.is())
                throw css::uno::RuntimeException();
            for (sal_Int32 pos = 0; pos < count; ++pos)
            {
                auto const& pathName = names.getConstArray()[pos];
                const bool readOnly = readOnly251(config, pathName);
""")
    s = once(s, '::cppu::IPropertyArrayHelper& PathSettings::getInfoHelper()\n{\n    return *m_pPropHelp;\n}', '')
    begin = s.index('        css::beans::Property*   pProp = nullptr;', s.index('const bool readOnly = readOnly251('))
    end = s.index('    m_pPropHelp.reset(new ', begin)
    fields = s[begin:end]
    if fields.count('rPath.sPathName') != 4 or fields.count('rPath.bIsReadonly') != 3:
        raise ValueError('review path properties')
    fields = fields.replace('rPath.sPathName', 'pathName').replace('rPath.bIsReadonly', 'readOnly')
    s = s[:begin] + ''.join('        '+line if line.strip() else line for line in fields.splitlines(True)) + '''        }
        catch (const css::container::NoSuchElementException&)
        {
            info.lock();
            if (revision == infoRevision251)
                throw;
            continue;
        }
        info.lock();
        if (revision != infoRevision251 || m_pPropHelp)
            continue;
        m_pPropHelp.reset(new ::cppu::OPropertyArrayHelper(descriptors, false));
        if (std::getenv("SST251_UI_TRACE"))
            std::fprintf(stderr, "paths251 descriptors %ld\\n", static_cast<long>(i));
    }
    return *m_pPropHelp;''' + s[s.index('\n', end):]
    s = once(s, '    OUStringBuffer sPathVal(256);', """    if (rPath.lInternalPaths.empty() && rPath.lUserPaths.empty())
        return rPath.sWritePath;
    if (rPath.sWritePath.isEmpty())
    {
        if (rPath.lInternalPaths.empty() && rPath.lUserPaths.size() == 1)
            return rPath.lUserPaths.front();
        if (rPath.lUserPaths.empty() && rPath.lInternalPaths.size() == 1)
            return rPath.lInternalPaths.front();
    }
    OUStringBuffer sPathVal(256);""")
    s = demand_values(s.replace('member m_lPropDesc', 'property descriptors'))
    if 'm_lPropDesc' in s:
        raise ValueError('descriptor access changed')
    return demand_directories(s, (src/'include/comphelper/propimplhelper.hxx').read_text())


def skip_unused_handler(s):
    start = '        try\n        {\n            // tdf#154308'
    end = '        catch(const css::uno::Exception&       ) {      }\n'
    i = s.index(start)
    j = s.index(end, i)+len(end)
    return s[:i]+'''        if (io_lMediaDescriptor.find(utl::MediaDescriptor::PROP_INTERACTIONHANDLER) == io_lMediaDescriptor.end()
            || io_lMediaDescriptor.find(utl::MediaDescriptor::PROP_AUTHENTICATIONHANDLER) == io_lMediaDescriptor.end())
        {
'''+''.join('    '+line if line.strip() else line for line in s[i:j].splitlines(True))+'        }\n'+s[j:]


if __name__ == '__main__':
    src, out = map(Path, sys.argv[1:])
    if src.resolve() == out.resolve():
        raise ValueError('use a separate output tree')
    loader = runpy.run_path(str(Path(__file__).with_name('load-arguments251.py')))['transform']
    files = {path: transform((src/path).read_text()) for path, transform in
             ((options, compact_options), (settings, lambda text: compact_settings(text, src)), (loadenv, lambda text: loader(skip_unused_handler(text))))}
    for path, contents in files.items():
        (out/path).parent.mkdir(parents=True, exist_ok=True)
        (out/path).write_text(contents)
