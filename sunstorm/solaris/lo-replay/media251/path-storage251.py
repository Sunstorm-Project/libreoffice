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


def compact_options(s):
    s = splice(s, 'typedef std::unordered_map<OUString, sal_Int32> NameToHandleMap;',
               '// class SvtPathOptions_Impl', '')
    s = splice(s, '        mutable std::unordered_map<SvtPathOptions::Paths, sal_Int32>',
               '        OUString                            m_aEmptyString;',
               '        o3tl::enumarray<SvtPathOptions::Paths, sal_Int32> m_aMapEnumToPropHandle;\n')
    s = splice(s, '        VarNameSet::const_iterator pIter', '        nPosition += nLength;',
               '''        for (auto const& item : aVarNameAttribute)
            if (item.aVarName == aSubString)
            {
                bConvertLocal = true;
                break;
            }

''')
    s = splice(s, '    // Create temporary hash map', '\n}', '''    // Keep the first matching handle. A missing key previously defaulted to zero.
    m_aMapEnumToPropHandle.fill(0);
    const auto properties = xPathSettings->getPropertySetInfo()->getProperties();
    for (auto const& path : aPropNames)
        for (auto const& property : properties)
            if (property.Name.getLength() == path.aPropName.getLength()
                && property.Name == path.aPropName)
            {
                m_aMapEnumToPropHandle[path.ePath] = property.Handle;
                break;
            }''')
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
    s = splice(s, '    m_lPropDesc.realloc(c*IDGROUP_COUNT);', '    for (auto const& path : m_lPaths)',
               '''    css::uno::Sequence<css::beans::Property> descriptors(c*IDGROUP_COUNT);
    auto plPropDesc = descriptors.getArray();
    css::uno::Sequence<OUString> names(c);
    auto base = names.getArray();

''')
    s = splice(s, '        const PathSettings::PathInfo& rPath = path.second;', '\n',
               '''        const PathSettings::PathInfo& rPath = path.second;
        base[i / IDGROUP_COUNT] = rPath.sPathName;''')
    s = splice(s, '    m_pPropHelp.reset(new ::cppu::OPropertyArrayHelper(m_lPropDesc', '\n',
               '''    m_pPropHelp.reset(new ::cppu::OPropertyArrayHelper(descriptors, false));
    m_pathNames = std::move(names);''')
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
