"""Apply after filter-storage.py to a private filter source tree."""
from pathlib import Path
import sys


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(old)
    return source.replace(old, new)


def adapt(root):
    folder = root / 'filter/source/config/cache'
    paths = [folder / name for name in (
        'basecontainer.cxx', 'filtercache.hxx', 'filtercache.cxx', 'filterfactory.cxx')]
    base, header, cache, factory = [path.read_text() for path in paths]
    # Locale and old-format registrations are needed for individual names.
    # The URL index and the synthetic default loader are needed together.
    base = replace(base, '    GetTheFilterCache().load(FilterCache::E_CONTAINS_STANDARD);',
                   '    GetTheFilterCache().load(FilterCache::E_CONTAINS_METADATA251);')
    header = replace(header, '            E_CONTAINS_CONTENTHANDLERS  = 16',
                     '''            E_CONTAINS_CONTENTHANDLERS  = 16,
            E_CONTAINS_METADATA251      = 32''')
    cache = replace(cache, '        impl_readOldFormat();', '''        impl_readOldFormat();
        m_eFillState = E_CONTAINS_METADATA251;''')
    cache = replace(cache, '    impl_load(eRequired);', '''    if (eRequired == E_CONTAINS_METADATA251)
        return;
    // A full catalogue query or edit needs a consistent index and default
    // loader. Include both sets in one validation when starting cold.
    impl_load(static_cast<EFillState>(eRequired | E_CONTAINS_STANDARD));''')
    cache = replace(cache, '    // a) The standard set of config value is needed.',
                    '''    const bool coldTypes251 = (eRequiredState & E_CONTAINS_TYPES)
        && !(m_eFillState & E_CONTAINS_STANDARD);
    // a) The standard set of config value is needed.''')
    cache = replace(cache, 'impl_loadSet(xTypes, E_TYPE, E_READ_STANDARD, &m_lTypes);',
                    '''impl_loadSet(xTypes, E_TYPE,
                         coldTypes251 ? E_READ_ALL : E_READ_STANDARD, &m_lTypes);''')
    cache = replace(cache, '        ((eRequiredState & E_CONTAINS_TYPES) == E_CONTAINS_TYPES) &&',
                    '''        !coldTypes251 &&
        ((eRequiredState & E_CONTAINS_TYPES) == E_CONTAINS_TYPES) &&''')
    # A failed validation must not turn a repeat query into a cache hit.
    anchor = '    // update fill state. Note: it\'s a bit field, which combines different parts.'
    cache = replace(cache, anchor, '    const auto previous251 = m_eFillState;\n' + anchor)
    cache = replace(cache, '''    // any data read?
    // yes! => validate it and update optimized structures.
    impl_validateAndOptimize();''', '''    try
    {
        impl_validateAndOptimize();
    }
    catch (...)
    {
        m_eFillState = previous251;
        throw;
    }''')
    # The frame loader factory calls getItem directly, bypassing BaseContainer.
    anchor = '    CacheItem aItem = impl_getItem(eType, sItem);'
    cache = replace(cache, anchor, '''    if (eType == E_FRAMELOADER)
        load(E_CONTAINS_STANDARD);
''' + anchor)
    detect_path = folder / 'typedetection.cxx'
    detect = detect_path.read_text()
    for anchor in ('    cache.detectFlatForURL(aURL, lFlatTypes);',
                   '    impl_getAllFormatTypes(aLock, aURL, stlDescriptor, lFlatTypes);'):
        # The second URL probe follows a full type request.
        indent = '    ' if 'impl_getAll' in anchor else ''
        line = '\n' + indent + anchor
        detect = replace(detect, line, '\n' + indent +
                         '    GetTheFilterCache().load(FilterCache::E_CONTAINS_STANDARD);' + line)
    detect_path.write_text(detect)
    for method, flag in [('getByName', 'true'), ('hasByName', 'false')]:
        start = base.index('BaseContainer::' + method + '(')
        end = base.index('\n}', start)
        part = replace(base[start:end], '    impl_loadOnDemand(aLock);', f'''    // Write transactions use their complete private snapshot.
    if (!m_pFlushCache && (m_eType == FilterCache::E_FILTER || m_eType == FilterCache::E_TYPE))
        GetTheFilterCache().prepareNamed251(m_eType, sItem, {flag});
    else
        impl_loadOnDemand(aLock);''')
        base = base[:start] + part + base[end:]
    anchor = '        bool hasItems(EItemType eType) const;'
    header = replace(header, anchor, anchor + '''
        void prepareNamed251(EItemType type, const OUString& name, bool descriptor);''')
    anchor = 'bool FilterCache::hasItems(EItemType eType) const'
    cache = replace(cache, anchor, '''// BaseContainer has initialized locale and legacy registrations. Keep
// optional type fields and full filters out of unrelated named lookups.
// Do this outside the UNO wrappers' catch blocks, like load().
void FilterCache::prepareNamed251(EItemType type, const OUString& name, bool descriptor)
{
    osl::MutexGuard lock(m_aMutex);
    const bool filter = type == E_FILTER;
    if (!filter)
        load(E_CONTAINS_STANDARD);
    if (m_eFillState & (filter ? E_CONTAINS_FILTERS : E_CONTAINS_TYPES))
        return;
    auto& items = impl_getItemList(type);
    auto found = items.find(name);
    if (!filter && (!descriptor || found == items.end()))
        return; // hasItem and impl_getItem already handle new and missing names.

    // Standard type records lack MediaType. Old-format filters lack
    // Enabled. A modern registration must supersede an old registration.
    const OUString key = filter ? PROPNAME_ENABLED : PROPNAME_MEDIATYPE;
    if (found != items.end() && found->second.find(key) != found->second.end())
        return;

    css::uno::Reference<css::container::XNameAccess> root(
        impl_openConfig(filter ? E_PROVIDER_FILTERS : E_PROVIDER_TYPES), css::uno::UNO_QUERY_THROW);
    try
    {
        css::uno::Reference<css::container::XNameAccess> entries(
            root->getByName(filter ? CFGSET_FILTERS : CFGSET_TYPES), css::uno::UNO_QUERY_THROW);
        if (filter && items.empty() && !entries->hasElements())
            throw css::uno::Exception(u"The list of filters is empty."_ustr, nullptr);
        if (!entries->hasByName(name))
            return; // Keep legacy-only registrations. Normal lookup handles absence.
        CacheItem value = impl_loadItem(entries, type, name, filter ? E_READ_ALL : E_READ_UPDATE);
        if (filter)
            items[name] = std::move(value);
        else
        {
            // A provider callback can refresh the map during the UNO call.
            auto current = items.find(name);
            if (current != items.end())
                current->second.update(value);
        }
    }
    catch (const css::uno::Exception& ex)
    {
        throw css::document::CorruptedFilterConfigurationException(
            "filter configuration, caught: " + ex.Message,
            css::uno::Reference<css::uno::XInterface>(), ex.Message);
    }
}

''' + anchor)
    anchor = '        lUNOFilters = GetTheFilterCache().getMatchingItemsByProps'
    factory = replace(factory, anchor, '''        GetTheFilterCache().load(FilterCache::E_CONTAINS_FILTERS);
''' + anchor)
    for path, text in zip(paths, (base, header, cache, factory)):
        path.write_text(text)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
