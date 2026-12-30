# SPDX-License-Identifier: MPL-2.0
"""Try URL matches before enumerating unrelated filters, retaining upstream priorities."""
from pathlib import Path
import runpy
import sys

folder = Path(sys.argv[1])/'filter/source/config/cache'
paths = [folder/p for p in ('filtercache.hxx', 'filtercache.cxx', 'cacheitem.hxx',
                            'typedetection.hxx', 'typedetection.cxx')]
fh, fc, ih, th, tc = [p.read_text() for p in paths]


def replace(src, old, new):
    if src.count(old) != 1:
        raise ValueError(old)
    return src.replace(old, new)


def region(src, start, stop, required, new):
    a = src.index(start)
    b = src.index(stop, a)
    if any(src[a:b].count(s) != 1 for s in required):
        raise ValueError('review upstream type detection: '+start)
    return replace(src, src[a:b], new)


decl = '        void checkFilter251(const OUString& name);'
fh = replace(fh, decl, decl+'''
        void collectTypes251(const OUString& selected, FlatDetection& types);
        void typePatterns251(const OUString& type, css::uno::Any& extensions,
                             css::uno::Any& patterns);''')
decl = '        StoredItem251& impl_getItem( EItemType eType, const OUString& sItem);'
fh = replace(fh, decl, decl+'\n'+decl.replace('impl_getItem', 'impl_lookup251'))
start = fc.index('StoredItem251& FilterCache::impl_getItem(')
end = fc.index('    /* Workaround for #137955#', start)
lookup = fc[start:end]
head = lookup[:lookup.index('{')+1]
body = fc[end:fc.index('\n}', end)]
if lookup.count('impl_loadItemOnDemand') != 1 or body.count('pIt->second') != 2:
    raise ValueError('review filter access and installed module check')
fc = replace(fc, lookup+body, Path(__file__).with_suffix('.inc').read_text()+'\n'
             + lookup.replace('impl_getItem(', 'impl_lookup251(')
             + '    return pIt->second;\n}\n\n'+head
             + '\n    auto& item = impl_lookup251(eType, sItem);\n'
             + body.replace('pIt->second', 'item'))
th = region(th, '    static void impl_getPreselectionForDocumentService(',
            '    /**\n     * Get all format types', ['impl_getTypeFromFilter('], '')
tc = region(tc, 'void TypeDetection::impl_getPreselectionForDocumentService(',
            'void TypeDetection::impl_getAllFormatTypes(', [
                'cache.getMatchingItemsByProps', 'TypeDetection::impl_getTypeFromFilter(',
                'impl_getPreselectionForType(', 'PROPNAME_TYPE'], '')
tc = replace(tc, '    CacheItem       aType;', '    css::uno::Any extensions, patterns;')
tc = replace(tc, 'aType = GetTheFilterCache().getItem(FilterCache::E_TYPE, sType);',
             'GetTheFilterCache().typePatterns251(sType, extensions, patterns);')
for field, var in [('EXTENSIONS','extensions'),('URLPATTERN','patterns')]:
    tc = replace(tc, 'aType[PROPNAME_'+field+'].get<', var+'.get<')
th = replace(th, '    static void impl_getAllFormatTypes(', '    static bool impl_getAllFormatTypes(')
th = replace(th, 'Get all format types that we handle.', 'Return true when only URL matches need to be tried initially.')
tc = replace(tc, 'void TypeDetection::impl_getAllFormatTypes(', 'bool TypeDetection::impl_getAllFormatTypes(')
tc = region(tc, '    // Get all filters that we have.', '    // Mark pre-selected type',
            ['cache.loadDiscovery251();', 'cache.getItemNames(', 'impl_getTypeFromFilter(',
             'detectFlatForURL(', 'SortByType()', 'EqualByType()'],
            '''    auto selected = rDescriptor.getUnpackedValueOrDefault(
        utl::MediaDescriptor::PROP_DOCUMENTSERVICE, OUString());
    auto sSelectedType = rDescriptor.getUnpackedValueOrDefault(
        utl::MediaDescriptor::PROP_TYPENAME, OUString());
    FlatDetection matches;
    GetTheFilterCache().detectFlatForURL(aParsedURL, matches);
    // A type hint only changes flags on its own candidate. If that
    // candidate is already a URL match it stays in the first group.
    // A service hint can affect multiple candidates across both groups.
    bool delayed = !matches.empty() && selected.isEmpty()
        && (sSelectedType.isEmpty()
            || std::find_if(matches.begin(), matches.end(), FindByType(sSelectedType)) != matches.end());
    if (!delayed && !filterCandidates251(selected, rFlatTypes))
        return false;
    for (const auto& match : matches)
    {
        auto it = std::find_if(rFlatTypes.begin(), rFlatTypes.end(), FindByType(match.sType));
        if (it == rFlatTypes.end())
            rFlatTypes.push_back(match);
        else
        {
            it->bMatchByPattern |= match.bMatchByPattern;
            it->bMatchByExtension |= match.bMatchByExtension;
        }
    }

''')
tc = replace(tc, '    OUString sSelectedType = rDescriptor.getUnpackedValueOrDefault(utl::MediaDescriptor::PROP_TYPENAME, OUString());\n', '')
# Equal types sort together. Prefer the marked one if several filters
# refer to this type. Merge URL flags only after coalescing duplicates.
tc = replace(tc, '        return r1.sType > r2.sType;\n    }\n};\n\nstruct EqualByType',
             '''        if (r1.sType == r2.sType)
            return r1.bPreselectedByDocumentService && !r2.bPreselectedByDocumentService;
        return r1.sType > r2.sType;
    }
};

struct EqualByType''')
tc = region(tc, '    // Mark all types preferred by the current document service', '\n}',
            ['impl_getPreselectionForDocumentService('], '''    // A filter can refer to a deleted type. Validate it before assigning priority.
    for (auto& candidate : rFlatTypes)
        if (candidate.bPreselectedByDocumentService)
        {
            candidate.bPreselectedByDocumentService = false;
            impl_getPreselectionForType(rGuard, candidate.sType, aParsedURL, rFlatTypes, true);
        }
    return delayed;''')
ih = replace(ih, '    bool bPreselectedByDocumentService;', '''    bool bPreselectedByDocumentService;
    sal_uInt8 rank251 = 0;''')
tc = replace(tc, '    size_t n =  std::size(ranks);', '''    constexpr size_t n = std::size(ranks);
    static_assert(n <= 255);''')
tc = replace(tc, '''        int rank1 = getFlatTypeRank(r1.sType);
        int rank2 = getFlatTypeRank(r2.sType);''', '''        int rank1 = r1.rank251;
        int rank2 = r2.rank251;''')
tc = replace(tc, '''        std::stable_sort(lFlatTypes.begin(), lFlatTypes.end(), SortByPriority());
        auto last = std::unique(lFlatTypes.begin(), lFlatTypes.end(), EqualByType());
        lFlatTypes.erase(last, lFlatTypes.end());''',
             '        prioritize251(lFlatTypes);')
# The URL-only stage and the rest of the search share one repair check,
# stream, interaction handler and last-chance result.
anchor = 'OUString SAL_CALL TypeDetection::queryTypeByDescriptor('
tc = replace(tc, anchor, Path(__file__).with_name('filter-priority251.inc').read_text()+'\n'+anchor)
tc = replace(tc, '        impl_getAllFormatTypes(aLock, aURL, stlDescriptor, lFlatTypes);',
             '        bool delayed = impl_getAllFormatTypes(aLock, aURL, stlDescriptor, lFlatTypes);')
tc = replace(tc, 'impl_detectTypeFlatAndDeep(stlDescriptor, lFlatTypes, bAllowDeep, sLastChance)',
             'impl_detectTypeFlatAndDeep(stlDescriptor, lFlatTypes, delayed, bAllowDeep, sLastChance)')
def delayed_argument(s):
    return replace(s, 'const FlatDetection&                 lFlatTypes    ,',
                   'FlatDetection& lFlatTypes, bool delayed,')
th, tc = delayed_argument(th), delayed_argument(tc)
tc = replace(tc, '''    for (auto const& flatTypeInfo : lFlatTypes)
    {
        if (m_bCancel)
            break;''', '''    for (size_t index = 0; !m_bCancel; ++index)
    {
        if (index == lFlatTypes.size())
        {
            if (!delayed)
                break;
            std::unique_lock guard(m_aMutex);
            remainingCandidates251(lFlatTypes);
            delayed = false;
            if (lFlatTypes.empty() || m_bCancel)
                break;
            index = 0;
        }
        const auto& flatTypeInfo = lFlatTypes[index];''')
fh, fc = runpy.run_path(str(Path(__file__).with_name('filter-extensions251.py')))['adapt'](fh, fc)
# The extension and pattern indices depend on types alone. Loading filters,
# frame loaders or handlers must not interpret type-name placeholders as
# descriptors or clear an already published URL index.
decl = '        void impl_validateAndOptimize();'
fh = replace(fh, decl, '''        bool m_typesChanged251 = true;
''' + decl)
for marker in ('    rList.erase(pItem);', '    rList[sItem] = std::move(aItem);'):
    fc = replace(fc, marker, '''    if (eType == E_TYPE)
        m_typesChanged251 = true;
''' + marker)
fc = replace(fc, '        m_lTypes = rClone.m_lTypes;', '''    {
        m_typesChanged251 = true;
        m_lTypes = rClone.m_lTypes;
    }''')
marker = '            impl_loadSet(xTypes, E_TYPE,'
if fc.count(marker) != 2:
    raise ValueError('review standard and full type loads')
fc = fc.replace(marker, '            m_typesChanged251 = true;\n' + marker)
marker = '        (*pList)[sItem] = impl_loadItem(xSet, eType, sItem, E_READ_ALL);'
fc = replace(fc, marker, '''        auto loaded = impl_loadItem(xSet, eType, sItem, E_READ_ALL);
        if (eType == E_TYPE)
            m_typesChanged251 = true;
        (*pList)[sItem] = std::move(loaded);''')
fc = replace(fc, '            pList->erase(pItemInCache);', '''        {
            if (eType == E_TYPE)
                m_typesChanged251 = true;
            pList->erase(pItemInCache);
        }''')
marker = '    for (auto const& elem : m_lTypes)'
fc = replace(fc, marker, '''    // Debug builds also validate references to newly loaded filters.
#if OSL_DEBUG_LEVEL == 0
    if (bSomeTypesShouldExist && m_typesChanged251)
#endif
    {
''' + marker)
marker = '    // create dependencies between the global default frame loader'
fc = replace(fc, marker, '''        m_typesChanged251 = false;
    }

''' + marker)
# The default loader usually stands alone. Write the ordered names directly
# into the UNO sequence instead of building and copying a temporary vector.
marker = '    // a) get list of all well known types'
stop = '    OUString sLogOut = sLog.makeStringAndClear();'
first, last = fc.index(marker), fc.index(stop, fc.index(marker))
old = fc[first:last]
if old.count('getItemNames(E_TYPE)') != 1 or old.count('containerToSequence(lTypes)') != 1:
    raise ValueError('review loader type exclusions')
split = old.index('    CacheItem& rDefaultLoader')
body = old[:split].rstrip()
fc = replace(fc, old, '''    css::uno::Sequence<OUString> loaderTypes251;
    if (m_lFrameLoaders.empty() ||
        (m_lFrameLoaders.size() == 1 && m_lFrameLoaders.begin()->first == sDefaultFrameLoader))
    {
        loaderTypes251.realloc(static_cast<sal_Int32>(m_lTypes.size()));
        auto out = loaderTypes251.getArray();
        for (const auto& entry : m_lTypes)
            *out++ = entry.first;
    }
    else
    {
''' + '\n'.join('    '+line if line else '' for line in body.splitlines()) + '''
        loaderTypes251 = comphelper::containerToSequence(lTypes);
    }

''' + old[split:].replace('comphelper::containerToSequence(lTypes)', 'loaderTypes251'))
# Public callers already hold the cache mutex. Both overloads only dispatch
# to a member and return its reference, which requires the outer lock.
for suffix in (' const', ''):
    begin = 'FilterCache::impl_getItemList(EItemType eType)' + suffix + '\n{'
    fc = region(fc, begin, '    switch(eType)', ['osl::MutexGuard aLock(m_aMutex);'],
                begin + '\n    // Caller holds m_aMutex through use of the returned list.\n')
base = folder/'basecontainer.cxx'
fh, fc, tc, basecode = runpy.run_path(str(Path(__file__).with_name('filter-url251.py')))['apply'](
    fh, fc, tc, base.read_text())
th, tc = runpy.run_path(str(Path(__file__).with_name('filter-requests251.py')))['detector'](th, tc)
for path, source in zip(paths + [base], (fh, fc, ih, th, tc, basecode), strict=True):
    path.write_text(source)
