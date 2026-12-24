"""Apply after filter-storage.py to a private filter source tree."""
from pathlib import Path
import sys


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(old)
    return source.replace(old, new)


def discovery(base, header, cache, factory, detect):
    # Preserve the full load for arbitrary property queries and edit snapshots.
    header = replace(header, 'E_CONTAINS_METADATA251      = 32',
                     '''E_CONTAINS_METADATA251      = 32,
            E_CONTAINS_DISCOVERY251     = 64''')
    anchor = '        void load(EFillState eRequired);'
    header = replace(header, anchor, anchor + '\n        void loadDiscovery251();')
    cache = replace(cache, 'css::uno::Sequence< OUString >(sStandardProps + 3, 7);',
                    '''css::uno::Sequence< OUString >{ PROPNAME_TYPE, PROPNAME_FILTERSERVICE,
                                        PROPNAME_DOCUMENTSERVICE, PROPNAME_FLAGS };''')
    anchor = 'void FilterCache::load(EFillState eRequired)'
    cache = replace(cache, anchor, '''// Enumeration owns the keys. Do not build all localized UI names and
// optional fields, or the URL index, for a list of supported services.
void FilterCache::loadDiscovery251()
{
    osl::MutexGuard lock(m_aMutex);
    if (m_eFillState & (E_CONTAINS_FILTERS | E_CONTAINS_DISCOVERY251))
        return;
    load(E_CONTAINS_METADATA251);
    css::uno::Reference<css::container::XNameAccess> filters(
        impl_openConfig(E_PROVIDER_FILTERS), css::uno::UNO_QUERY_THROW);
    impl_loadSet(filters, E_FILTER, E_READ_STANDARD, &m_lFilters);
    if (m_lFilters.empty())
        throw css::document::CorruptedFilterConfigurationException(
            u"filter configuration: the list of filters is empty"_ustr,
            css::uno::Reference<css::uno::XInterface>(), u"The list of filters is empty."_ustr);
    m_eFillState = static_cast<EFillState>(m_eFillState | E_CONTAINS_DISCOVERY251);
}

''' + anchor)
    # Every full and legacy record has Name. A discovery record uses only
    # the map key, so it can never be mistaken for a complete descriptor.
    cache = replace(cache, '''    aItem[PROPNAME_NAME] <<= sItem;
    switch(eType)''', '''    if (eType != E_FILTER || eOption != E_READ_STANDARD)
        aItem[PROPNAME_NAME] <<= sItem;
    switch(eType)''')
    anchor = '        CacheItemList::iterator pItem = pCache->find(rItem);'
    cache = replace(cache, anchor, anchor + '''
        // A named read may already have loaded the complete current record.
        // Old-format items lack Enabled and must yield to current overrides.
        if (eType == E_FILTER && eOption == E_READ_STANDARD && pItem != pCache->end()
            && pItem->second.find(PROPNAME_ENABLED) != pItem->second.end())
            continue;''')
    anchor = '    if (!filter && (!descriptor || found == items.end()))'
    cache = replace(cache, anchor, '''    if (filter && !descriptor && found != items.end())
        return;
''' + anchor)
    cache = replace(cache, '''        if (!entries->hasByName(name))
            return; // Keep legacy-only registrations. Normal lookup handles absence.''',
                    '''        if (!entries->hasByName(name))
        {
            auto current = items.find(name);
            if (filter && current != items.end()
                && current->second.find(PROPNAME_NAME) == current->second.end())
                items.erase(current);
            return; // Keep legacy-only registrations. Normal lookup handles absence.
        }''')
    # Property matching examines just the requested fields. UNO enumeration
    # retrieves the complete descriptor later through getByName.
    anchor = '        void loadDiscovery251();'
    header = replace(header, anchor, anchor + '''
        bool loadMatching251(EItemType type, std::span<const css::beans::NamedValue> props);''')
    anchor = 'void FilterCache::loadDiscovery251()'
    cache = replace(cache, anchor, '''bool FilterCache::loadMatching251(EItemType type, std::span<const css::beans::NamedValue> props)
{
    if (type != E_FILTER && type != E_TYPE)
        return false;
    const auto& fields = type == E_FILTER ? m_aStandardProps[E_READ_STANDARD]
                                          : m_aTypeProps[E_READ_STANDARD];
    for (const auto& prop : props)
    {
        if (type == E_TYPE && prop.Name == PROPNAME_NAME)
            continue;
        if (std::find(fields.begin(), fields.end(), prop.Name) == fields.end())
            return false;
    }
    if (type == E_FILTER)
        loadDiscovery251();
    else if (props.empty())
        loadTypeNames251();
    else
        load(E_CONTAINS_STANDARD);
    return true;
}

''' + anchor)
    start = base.index('BaseContainer::createSubSetEnumerationByProperties(')
    end = base.index('\n}', start)
    part = replace(base[start:end], '    impl_loadOnDemand(aLock);',
                   '''    if (m_pFlushCache || !GetTheFilterCache().loadMatching251(m_eType, std::span(lProperties)))
        impl_loadOnDemand(aLock);''')
    base = base[:start] + part + base[end:]
    # Direct factory creation bypasses BaseContainer::getByName.
    anchor = '    CacheItem aItem = impl_getItem(eType, sItem);'
    cache = replace(cache, anchor, '''    if (eType == E_FILTER)
        prepareNamed251(eType, sItem, true);
''' + anchor)
    # The initial preparation and UNO packing take separate cache locks.
    # A concurrent enumeration must never leak a reduced descriptor.
    anchor = '    const CacheItem& rItem = impl_getItem(eType, sItem);'
    cache = replace(cache, anchor, '''    if (eType == E_FILTER)
    {
        auto found = m_lFilters.find(sItem);
        if (found != m_lFilters.end() && found->second.find(PROPNAME_NAME) == found->second.end())
            impl_loadItemOnDemand(E_FILTER, sItem);
    }
''' + anchor)
    for method in ('getElementNames', 'hasElements'):
        start = base.index('BaseContainer::' + method + '(')
        end = base.index('\n}', start)
        part = replace(base[start:end], '    impl_loadOnDemand(aLock);',
                       '''    if (!m_pFlushCache && m_eType == FilterCache::E_FILTER)
        GetTheFilterCache().loadDiscovery251();
    else if (!m_pFlushCache && m_eType == FilterCache::E_TYPE)
        GetTheFilterCache().load(FilterCache::E_CONTAINS_STANDARD);
    else
        impl_loadOnDemand(aLock);''')
        base = base[:start] + part + base[end:]
    factory = replace(factory, 'GetTheFilterCache().load(FilterCache::E_CONTAINS_FILTERS);',
                      'GetTheFilterCache().loadDiscovery251();')
    factory = replace(factory, '            impl_loadOnDemand(aLock);',
                      '''            if (impl_getWorkingCache(aLock) == &GetTheFilterCache())
                GetTheFilterCache().loadDiscovery251();
            else
                impl_loadOnDemand(aLock);''')
    anchor = 'cache.load(FilterCache::E_CONTAINS_FILTERS);'
    if detect.count(anchor) != 4:
        raise ValueError('review type detection property requirements')
    detect = detect.replace(anchor, 'cache.loadDiscovery251();')
    return base, header, cache, factory, detect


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
    // Only type requests need descriptors. Loader ownership is a set
    // difference over names, even when there are custom frame loaders.
#if OSL_DEBUG_LEVEL > 0
    // Diagnostic builds also cross-check all type/filter references.
    eRequired = static_cast<EFillState>(eRequired | E_CONTAINS_STANDARD);
#endif
    if (eRequired & E_CONTAINS_TYPES)
        eRequired = static_cast<EFillState>(eRequired | E_CONTAINS_STANDARD);
    if ((eRequired & E_CONTAINS_FRAMELOADERS) && !(eRequired & E_CONTAINS_STANDARD))
    {
        loadTypeNames251();
        if ((m_eFillState & eRequired) == eRequired)
            return;
    }
    impl_load(eRequired);''')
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
    # Read-only operations can stay partial. Promote before taking a
    # write snapshot so a clone never publishes an incomplete catalogue.
    anchor = '        m_pFlushCache = GetTheFilterCache().clone();'
    base = replace(base, anchor, '''    {
        auto& shared = GetTheFilterCache();
        shared.load(FilterCache::E_CONTAINS_STANDARD);
        m_pFlushCache = shared.clone();
    }''')
    # A filter-only load still rejects an empty set. Neither that load
    # nor the content handler set changes loader ownership or URL routing.
    anchor = '    const auto previous251 = m_eFillState;'
    cache = replace(cache, anchor, '''#if OSL_DEBUG_LEVEL == 0
    if (!(eRequiredState & (E_CONTAINS_STANDARD | E_CONTAINS_FRAMELOADERS)))
    {
        if ((eRequiredState & E_CONTAINS_FILTERS) && m_lFilters.empty())
            throw css::document::CorruptedFilterConfigurationException(
                u"filter configuration: the list of filters is empty"_ustr,
                css::uno::Reference<css::uno::XInterface>(), u"The list of filters is empty."_ustr);
        m_eFillState = static_cast<EFillState>(m_eFillState | eRequiredState);
        return;
    }
#endif
''' + anchor)
    # The frame loader factory calls getItem directly, bypassing BaseContainer.
    anchor = '    CacheItem aItem = impl_getItem(eType, sItem);'
    cache = replace(cache, anchor, '''    if (eType == E_FRAMELOADER)
        load(E_CONTAINS_FRAMELOADERS);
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
    paths.append(detect_path)
    texts = discovery(base, header, cache, factory, detect)
    for path, text in zip(paths, texts, strict=True):
        path.write_text(text)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
