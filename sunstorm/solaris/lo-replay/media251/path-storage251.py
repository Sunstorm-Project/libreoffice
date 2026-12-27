"""Compact the two sides of the office path service in an isolated source tree."""
from pathlib import Path
import sys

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


def compact_settings(s):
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
    css::uno::Sequence<sal_Bool> m_readOnly251;
    std::unique_ptr<::cppu::OPropertyArrayHelper> m_pPropHelp;
""")
    s = once(s, '    m_pPropHelp.reset();', '''    std::lock_guard info(m_infoMutex251);
    m_pPropHelp.reset();''')
    # The public base-name getter already holds the key. It needs neither
    # a sorted property list nor a round trip through a transient handle.
    s = once(s, '    explicit PathSettings(', """    css::uno::Any SAL_CALL getPropertyValue(OUString const& name) override;

    explicit PathSettings(""")
    s = splice(s, '    sal_Int32 c = static_cast<sal_Int32>(m_lPaths.size());',
               '        css::beans::Property*   pProp = nullptr;', """
    const sal_Int32 count = static_cast<sal_Int32>(m_lPaths.size());
    css::uno::Sequence<OUString> names(count);
    css::uno::Sequence<sal_Bool> flags(count);
    auto base = names.getArray();
    auto readOnly = flags.getArray();
    for (auto const& path : m_lPaths)
    {
        *base++ = path.second.sPathName;
        *readOnly++ = path.second.bIsReadonly;
    }
    std::lock_guard info(m_infoMutex251);
    m_pathNames = std::move(names);
    m_readOnly251 = std::move(flags);
    if (std::getenv("SST251_UI_TRACE"))
        std::fprintf(stderr, "paths251 snapshot %ld\\n", static_cast<long>(count));
    m_pPropHelp.reset();
}

css::uno::Any SAL_CALL PathSettings::getPropertyValue(OUString const& name)
{
    std::unique_lock g(m_aMutex);
    // Extended and potentially ambiguous names retain UNO descriptor rules.
    if (name.indexOf('_') == -1)
    {
        auto found = m_lPaths.find(name);
        if (found == m_lPaths.end())
            throw css::beans::UnknownPropertyException(name);
        return css::uno::Any(impl_convertPath2OldStyle(found->second));
    }
    return getPropertyValueImpl(g, name);
}

::cppu::IPropertyArrayHelper& PathSettings::getInfoHelper()
{
    std::lock_guard info(m_infoMutex251);
    if (m_pPropHelp)
        return *m_pPropHelp;
    const sal_Int32 count = m_pathNames.getLength();
    css::uno::Sequence<css::beans::Property> descriptors(count*IDGROUP_COUNT);
    auto plPropDesc = descriptors.getArray();
    sal_Int32 i = 0;
    for (sal_Int32 pos = 0; pos < count; ++pos)
    {
        auto const& pathName = m_pathNames.getConstArray()[pos];
        const bool readOnly = m_readOnly251.getConstArray()[pos];
""")
    s = once(s, '::cppu::IPropertyArrayHelper& PathSettings::getInfoHelper()\n{\n    return *m_pPropHelp;\n}', '')
    s = splice(s, '    m_pPropHelp.reset(new ::cppu::OPropertyArrayHelper(m_lPropDesc', '\n',
               """    m_pPropHelp.reset(new ::cppu::OPropertyArrayHelper(descriptors, false));
    if (std::getenv("SST251_UI_TRACE"))
        std::fprintf(stderr, "paths251 descriptors %ld\\n", static_cast<long>(i));
    return *m_pPropHelp;""")
    begin = s.index('    auto plPropDesc = descriptors.getArray();')
    end = s.index('    m_pPropHelp.reset(new ', begin)
    fields = s[begin:end]
    if fields.count('rPath.sPathName') != 4 or fields.count('rPath.bIsReadonly') != 3:
        raise ValueError('review path properties')
    s = once(s, fields, fields.replace('rPath.sPathName', 'pathName').replace('rPath.bIsReadonly', 'readOnly'))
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
    s = splice(s, 'OUString impl_extractBaseFromPropName(', 'PathSettings::PathInfo* PathSettings::impl_getPathAccess(', '')
    for space in ('            ', '     '):
        s = splice(s, '    const css::beans::Property&'+space+'rProp = m_lPropDesc[nHandle];',
                   '    PathSettings::PathHash::',
                   '''    const OUString& sProp = m_pathNames.getConstArray()[nHandle / IDGROUP_COUNT];
''')
    check = 'if (nHandle > (m_pathNames.getLength()*IDGROUP_COUNT-1))'
    if s.count(check) != 2 or 'm_lPropDesc' in s.replace('member m_lPropDesc', ''):
        raise ValueError('descriptor access changed')
    return s.replace(check, 'if (nHandle < 0 || nHandle / IDGROUP_COUNT >= m_pathNames.getLength())').replace(
        'member m_lPropDesc', 'property descriptors')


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
    files = {path: transform((src/path).read_text()) for path, transform in
             ((options, compact_options), (settings, compact_settings), (loadenv, skip_unused_handler))}
    for path, contents in files.items():
        (out/path).parent.mkdir(parents=True, exist_ok=True)
        (out/path).write_text(contents)
