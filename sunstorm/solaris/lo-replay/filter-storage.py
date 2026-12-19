"""Project only the fields used by filter discovery, keeping full UNO descriptors intact."""
from pathlib import Path
import sys

folder = Path('filter/source/config/cache')
files = ('filtercache.hxx', 'filtercache.cxx', 'filterfactory.cxx', 'typedetection.cxx')


def adapt(root):
    paths = [root / folder / f for f in files]
    header, cache, factory, detect = [p.read_text() for p in paths]

    def change(source, old, new):
        if source.count(old) != 1:
            raise ValueError(old)
        return source.replace(old, new)

    anchor = '        CacheItem getItem(      EItemType        eType,\n                                  const OUString& sItem);'
    header = change(header, anchor, anchor + '''

        css::uno::Any itemValue251(EItemType type, const OUString& name,
                                  const OUString& key);
        sal_Int32 filterFlags251(const OUString& name, OUString* service = nullptr);
        void checkFilter251(const OUString& name);''')
    anchor = 'CacheItem& FilterCache::impl_getItem('
    cache = change(cache, anchor, '''// Keep the existing lazy lookup and installed-module checks. Never
// return a reference into the cache after releasing the lock.
css::uno::Any FilterCache::itemValue251(EItemType type, const OUString& name,
                                       const OUString& key)
{
    osl::MutexGuard lock(m_aMutex);
    return impl_getItem(type, name).getValue(key);
}

sal_Int32 FilterCache::filterFlags251(const OUString& name, OUString* service)
{
    osl::MutexGuard lock(m_aMutex);
    const CacheItem& item = impl_getItem(E_FILTER, name);
    if (service)
        *service = item.getUnpackedValueOrDefault(PROPNAME_DOCUMENTSERVICE, OUString());
    return item.getUnpackedValueOrDefault(PROPNAME_FLAGS, sal_Int32(0));
}

void FilterCache::checkFilter251(const OUString& name)
{
    osl::MutexGuard lock(m_aMutex);
    impl_getItem(E_FILTER, name);
}

''' + anchor)
    cache = change(cache, '    std::vector<OUString> lKeys;\n    for (auto const& elem : rList)',
                   '    std::vector<OUString> lKeys;\n    lKeys.reserve(rList.size());\n    for (auto const& elem : rList)')
    # Keep snapshot order and iteration over names. No cache iterator survives a UNO call.
    factory = change(factory, '    std::vector<OUString> lResult      ;',
                     '    size_t matched = 0;')
    factory = change(factory, '            const CacheItem aFilter = pCache->getItem(FilterCache::E_FILTER, filterName);',
                     '''            OUString sCheckValue;
            const sal_Int32 nCheckValue = pCache->filterFlags251(filterName, &sCheckValue);''')
    for stmt in ('OUString sCheckValue = aFilter.getUnpackedValueOrDefault(PROPNAME_DOCUMENTSERVICE, OUString());',
                 'sal_Int32 nCheckValue = aFilter.getUnpackedValueOrDefault(PROPNAME_FLAGS, sal_Int32(0));'):
        factory = change(factory, '            '+stmt+'\n', '')
    factory = change(factory, '            lResult.push_back(filterName);',
                     '''            if (&lFilterNames[matched] != &filterName)
                lFilterNames[matched] = filterName;
            ++matched;''')
    factory = change(factory, '    return lResult;', '''    lFilterNames.resize(matched);
    return lFilterNames;''')
    factory = change(factory, '''                const CacheItem aFilter = m_pCache->getItem(FilterCache::E_FILTER, sFilter);
                sal_Int32 nFlags  = aFilter.getUnpackedValueOrDefault(PROPNAME_FLAGS, (sal_Int32(0)));''',
                     '                const sal_Int32 nFlags = m_pCache->filterFlags251(sFilter);')
    for indent, name in ((20, 'filter'), (16, 'sFilter')):
        sep = '\n'+' '*indent
        detect = change(detect, sep.join([f'CacheItem aFilter = cache.getItem(FilterCache::E_FILTER, {name});',
                                         'sal_Int32 nFlags  = 0;', 'aFilter[PROPNAME_FLAGS] >>= nFlags;']),
                        f'const sal_Int32 nFlags = cache.filterFlags251({name});')
    detect = change(detect, '''        CacheItem aType = cache.getItem(FilterCache::E_TYPE, sType);
        aType[PROPNAME_PREFERREDFILTER] >>= sFilter;
        cache.getItem(FilterCache::E_FILTER, sFilter);''',
                    '''        cache.itemValue251(FilterCache::E_TYPE, sType, PROPNAME_PREFERREDFILTER) >>= sFilter;
        cache.checkFilter251(sFilter);''')
    detect = change(detect, '''            CacheItem aType = GetTheFilterCache().getItem(FilterCache::E_TYPE, sFlatType);
            aLock.unlock();

            OUString sDetectService;
            aType[PROPNAME_DETECTSERVICE] >>= sDetectService;''',
                    '''            auto detector = GetTheFilterCache().itemValue251(
                FilterCache::E_TYPE, sFlatType, PROPNAME_DETECTSERVICE);
            aLock.unlock();

            OUString sDetectService;
            detector >>= sDetectService;''')
    detect = change(detect, '''        CacheItem aFilter = cache.getItem(FilterCache::E_FILTER, sFilter);
        OUString sType;
        aFilter[PROPNAME_TYPE] >>= sType;''', '''        OUString sType;
        cache.itemValue251(FilterCache::E_FILTER, sFilter, PROPNAME_TYPE) >>= sType;''')
    detect = change(detect, '''    CacheItem aFilter;
    try
    {
        aFilter = GetTheFilterCache().getItem(FilterCache::E_FILTER, rFilterName);''',
                    '''    OUString aType;
    try
    {
        GetTheFilterCache().itemValue251(FilterCache::E_FILTER, rFilterName, PROPNAME_TYPE) >>= aType;''')
    detect = change(detect, '''    OUString aType;
    aFilter[PROPNAME_TYPE] >>= aType;
    return aType;''', '    return aType;')
    for path, text in zip(paths, (header, cache, factory, detect)):
        path.write_text(text)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
