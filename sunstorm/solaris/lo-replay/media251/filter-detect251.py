# SPDX-License-Identifier: MPL-2.0
"""Build one type candidate list per descriptor, retaining the upstream priorities."""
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
tc = region(tc, '    // Get all filters that we have.', '    {\n        // Get all types that match the URL alone.',
            ['cache.loadDiscovery251();', 'cache.getItemNames(', 'impl_getTypeFromFilter(', 'rFlatTypes.push_back('],
            '''    auto selected = rDescriptor.getUnpackedValueOrDefault(
        utl::MediaDescriptor::PROP_DOCUMENTSERVICE, OUString());
    try
    {
        auto& cache = GetTheFilterCache();
        cache.loadDiscovery251();
        cache.collectTypes251(selected, rFlatTypes);
    }
    catch (const container::NoSuchElementException&)
    {
        return;
    }

''')
# Equal types sort together. Prefer the marked one if several filters
# refer to this type. Merge URL flags only after coalescing duplicates.
tc = replace(tc, '        return r1.sType > r2.sType;\n    }\n};\n\nstruct EqualByType',
             '''        if (r1.sType == r2.sType)
            return r1.bPreselectedByDocumentService && !r2.bPreselectedByDocumentService;
        return r1.sType > r2.sType;
    }
};

struct EqualByType''')
a = tc.index('    // Remove duplicates.')
b = tc.index('    // Mark pre-selected type', a)
block = tc[a:b]
anchor = '    {\n        // Get all types that match the URL alone.'
tc = replace(replace(tc, block, ''), anchor, block.replace('std::stable_sort', 'std::sort')+anchor)
tc = region(tc, '    // Mark all types preferred by the current document service', '\n}',
            ['impl_getPreselectionForDocumentService('], '''    // A filter can refer to a deleted type. Validate it before assigning priority.
    for (auto& candidate : rFlatTypes)
        if (candidate.bPreselectedByDocumentService)
        {
            candidate.bPreselectedByDocumentService = false;
            impl_getPreselectionForType(rGuard, candidate.sType, aParsedURL, rFlatTypes, true);
        }''')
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
             '''        for (auto& candidate : lFlatTypes)
            candidate.rank251 = static_cast<sal_uInt8>(getFlatTypeRank(candidate.sType));
        std::sort(lFlatTypes.begin(), lFlatTypes.end(), SortByPriority());''')
fh, fc = runpy.run_path(str(Path(__file__).with_name('filter-extensions251.py')))['adapt'](fh, fc)
for path, source in zip(paths, (fh, fc, ih, th, tc), strict=True):
    path.write_text(source)
