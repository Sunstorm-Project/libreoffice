# SPDX-License-Identifier: MPL-2.0
"""Separate type names, URL registration, descriptor reads and full enumeration."""
from pathlib import Path


def apply(header, cache, detect, base):
    def sub(text, old, new, expected=1):
        if text.count(old) != expected:
            raise ValueError(('review type loading', old, text.count(old)))
        return text.replace(old, new)

    header = sub(header, 'E_CONTAINS_DISCOVERY251     = 64',
                 '''E_CONTAINS_DISCOVERY251     = 64,
            E_TYPE_NAMES251 = 128,
            E_URL_INDEX251 = 256''')
    header = sub(header, '        void loadDiscovery251();', '''        void loadDiscovery251();
        bool hasType251(const OUString* name);
        void loadTypeNames251();
        void loadURL251();''')
    header = sub(header, '        bool m_typesChanged251 = true;', '''        bool m_typesChanged251 = true;
        unsigned m_typeRevision251 = 0;
        void invalidateTypes251() {
            ++m_typeRevision251;
            m_typesChanged251 = true;
            m_eFillState = static_cast<EFillState>(m_eFillState & ~E_URL_INDEX251);
        }
        static void registerURL251(ExtensionIndex251&, CacheItemRegistration&, const OUString&,
                                   const css::uno::Sequence<OUString>&,
                                   const css::uno::Sequence<OUString>&, bool, size_t);''')
    cache = sub(cache, 'm_typesChanged251 = true;', 'invalidateTypes251();', 7)
    # The same insertion code controls preferred and duplicate precedence in
    # both paths. Rebuild from scratch on changes, including removed suffixes.
    start = cache.index('        for (const OUString& rExt : std::as_const(lExtensions))')
    end = cache.index('#if OSL_DEBUG_LEVEL', start)
    loop = cache[start:end]
    if not all(loop.count(key) == 1 for key in ('m_lExtensions2Types.add(',
                                                'm_lURLPattern2Types[', 'm_lTypes.size()')):
        raise ValueError('review URL ordering')
    cache = sub(cache, loop, '''        registerURL251(m_lExtensions2Types, m_lURLPattern2Types, sType,
                       lExtensions, lURLPattern, bPreferred, m_lTypes.size());

''')
    loop = loop.replace('m_lTypes.size()', 'count').replace('m_lExtensions2Types', 'extensions')
    loop = loop.replace('m_lURLPattern2Types', 'patterns')
    marker = '// Enumeration owns the keys. Do not build all localized UI names and'
    helper = '''void FilterCache::registerURL251(ExtensionIndex251& extensions,
    CacheItemRegistration& patterns, const OUString& sType,
    const css::uno::Sequence<OUString>& lExtensions,
    const css::uno::Sequence<OUString>& lURLPattern, bool bPreferred, size_t count)
{
''' + '\n'.join(line[4:] for line in loop.rstrip().splitlines()) + '\n}\n\n'
    cache = sub(cache, marker, helper + Path(__file__).with_suffix('.inc').read_text() + '\n' + marker)
    cache = sub(cache, '    for (auto const& elem : m_lTypes)', '''    m_lExtensions2Types = ExtensionIndex251();
    m_lURLPattern2Types.clear();
    for (auto const& elem : m_lTypes)''')
    # A partial clone can be promoted by a write transaction. Never run
    # descriptor validation against a directory of names alone.
    marker = '    // renew all dependencies and optimizations\n    // Because we'
    cache = sub(cache, marker, '''    if ((m_eFillState & E_TYPE_NAMES251) && !(m_eFillState & E_CONTAINS_STANDARD))
    {
        load(E_CONTAINS_STANDARD);
        return;
    }
''' + marker)
    marker = '    // renew all dependencies and optimizations\n    impl_validateAndOptimize();'
    cache = sub(cache, marker, '''    // A flush must still write modifications after promoting a partial clone.
    if ((m_eFillState & E_TYPE_NAMES251) && !(m_eFillState & E_CONTAINS_STANDARD))
        load(E_CONTAINS_STANDARD);
    else
        impl_validateAndOptimize();''')
    # Name-only probes do not fetch even the routing fields. Descriptors
    # retain the standard-then-update order of the original provider.
    cache = sub(cache, '''    if (!filter)
        load(E_CONTAINS_STANDARD);''', '''    if (!filter)
        loadTypeNames251();''')
    cache = sub(cache, '''        CacheItem value = impl_loadItem(entries, type, name, filter ? E_READ_ALL : E_READ_UPDATE);''',
                '''        if (!filter)
            ensureType251(name, &entries);
        CacheItem value = impl_loadItem(entries, type, name, filter ? E_READ_ALL : E_READ_UPDATE);''')
    anchor = '        void impl_validateAndOptimize();'
    header = sub(header, anchor, '        void ensureType251(const OUString& name, const css::uno::Reference<css::container::XNameAccess>* opened = nullptr);\n' + anchor)
    anchor = 'StoredItem251& FilterCache::impl_lookup251('
    cache = sub(cache, anchor, '''void FilterCache::ensureType251(const OUString& name,
    const css::uno::Reference<css::container::XNameAccess>* opened)
{
    if (!(m_eFillState & E_TYPE_NAMES251) || (m_eFillState & E_CONTAINS_STANDARD))
        return;
    {
        const auto found = m_lTypes.find(name);
        if (found == m_lTypes.end() || !found->second.pendingType251())
            return;
    }
    css::uno::Reference<css::container::XNameAccess> types;
    if (!opened)
    {
        css::uno::Reference<css::container::XNameAccess> root(
            impl_openConfig(E_PROVIDER_TYPES), css::uno::UNO_QUERY_THROW);
        types.set(root->getByName(CFGSET_TYPES), css::uno::UNO_QUERY_THROW);
        opened = &types;
    }
    auto row = impl_standard251(*opened, E_TYPE, name);
    auto found = m_lTypes.find(name);
    if (found != m_lTypes.end() && found->second.pendingType251())
        found->second = std::move(row);
}

''' + anchor)
    start = cache.index(anchor)
    pos = cache.index('    CacheItemList& rList = impl_getItemList(eType);', start)
    cache = cache[:pos] + '''    if (eType == E_TYPE)
        ensureType251(sItem);
''' + cache[pos:]
    detect = sub(detect, 'GetTheFilterCache().load(FilterCache::E_CONTAINS_STANDARD);',
                 'GetTheFilterCache().loadURL251();', 2)
    base = sub(base, 'GetTheFilterCache().load(FilterCache::E_CONTAINS_STANDARD);',
               'GetTheFilterCache().loadTypeNames251();', 2)
    start = base.index('BaseContainer::hasByName(')
    end = base.index('\n}', start)
    block = base[start:end]
    base = sub(base, block, sub(block,
               '    // Write transactions use their complete private snapshot.',
               '''    if (!m_pFlushCache && m_eType == FilterCache::E_TYPE)
        return GetTheFilterCache().hasType251(&sItem);
    // Write transactions use their complete private snapshot.''').replace(
                   '(m_eType == FilterCache::E_FILTER || m_eType == FilterCache::E_TYPE)',
                   'm_eType == FilterCache::E_FILTER'))
    start = base.index('BaseContainer::hasElements(')
    end = base.index('\n}', start)
    block = base[start:end]
    base = sub(base, block, sub(block, '        GetTheFilterCache().loadTypeNames251();',
                                '        return GetTheFilterCache().hasType251(nullptr);'))
    base = sub(base, '#include <comphelper/enumhelper.hxx>',
               '#include "constant.hxx"\n#include <comphelper/enumhelper.hxx>')
    # A single Name condition matches the map key. Return the existing
    # lazy enumeration so descriptors are read only by nextElement().
    marker = '    if (m_pFlushCache || !GetTheFilterCache().loadMatching251('
    base = sub(base, marker, '''    if (!m_pFlushCache && m_eType == FilterCache::E_TYPE &&
        lProperties.getLength() == 1 && lProperties[0].Name == PROPNAME_NAME)
    {
        OUString name;
        if ((lProperties[0].Value >>= name) && GetTheFilterCache().hasType251(&name))
            lKeys.push_back(name);
        aLock.unlock();
        return new ::comphelper::OEnumerationByName(this, std::move(lKeys));
    }
''' + marker)
    return header, cache, detect, base
