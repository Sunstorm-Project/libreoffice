"""Keep bulk discovery rows in the UNO sequences supplied by configuration."""
from pathlib import Path
import sys

media = Path(__file__).resolve().parent
folder = Path(sys.argv[1])/'filter/source/config/cache'
paths = [folder/name for name in ('cacheitem.hxx','cacheitem.cxx','filtercache.hxx','filtercache.cxx')]
ih, ic, fh, fc = [path.read_text() for path in paths]


def replace(text, before, after, count=1):
    if text.count(before) != count:
        raise ValueError(before)
    return text.replace(before, after)


ih = replace(ih, '<com/sun/star/uno/Sequence.h>', '<com/sun/star/uno/Sequence.hxx>')
ih = replace(ih, '#include <span>', '#include <span>\n#include <memory>\n#include <cassert>')
anchor = '/** @short  represent an item list'
ih = replace(ih, anchor, (media/'filter-entry251.hxx').read_text() + '\n' + anchor)
ih = replace(ih, 'CacheItem > CacheItemList;', 'StoredItem251 > CacheItemList;')
# Mutable Sequence iterators detach shared UNO storage. The two inputs
# here are read-only and often shared by every row in a type search.
ic = '#include <utility>\n' + ic
ic = replace(ic, 'uno_s2.begin()', 'std::as_const(uno_s2).begin()')
ic = replace(ic, 'uno_s2.end()', 'std::as_const(uno_s2).end()')
ic = replace(ic, 'elem : uno_s1)', 'elem : std::as_const(uno_s1))')
anchor = 'bool CacheItem::haveProps('
ic = replace(ic, anchor, (media/'filter-entry251.inc').read_text() + '\n' + anchor)
fh = replace(fh, 'CacheItem& impl_getItem(', 'StoredItem251& impl_getItem(')
anchor = '        CacheItem impl_loadItem('
fh = replace(fh, anchor, '''        StoredItem251 impl_standard251(
            const css::uno::Reference<css::container::XNameAccess>& xSet,
            EItemType eType, const OUString& sItem);

''' + anchor)
fc = replace(fc, 'CacheItem& FilterCache::impl_getItem(', 'StoredItem251& FilterCache::impl_getItem(')
fc = replace(fc, 'CacheItem aItem = impl_getItem(eType, sItem);',
             'CacheItem aItem = impl_getItem(eType, sItem).snapshot();')
fc = replace(fc, 'const CacheItem& rItem = impl_getItem(eType, sItem);',
             'const CacheItem& rItem = impl_getItem(eType, sItem).edit();')
fc = replace(fc, 'const CacheItem& item = impl_getItem(E_FILTER, name);',
             'const StoredItem251& item = impl_getItem(E_FILTER, name);')
fc = replace(fc, 'CacheItem& rFilter = pIt->second;', 'auto& rFilter = pIt->second;')
fc = replace(fc, 'rFilter[PROPNAME_DOCUMENTSERVICE] >>= sDocService;',
             '''if (const auto* service = rFilter.lookup(PROPNAME_DOCUMENTSERVICE))
            *service >>= sDocService;
        else
            rFilter.edit()[PROPNAME_DOCUMENTSERVICE] >>= sDocService;''')
fc = replace(fc, 'elem.second.haveProps(lIProps)', 'elem.second.matches(lIProps, true)')
fc = replace(fc, 'elem.second.dontHaveProps(lEProps)', 'elem.second.matches(lEProps, false)')
for obj, key, op in [('found','key','!='), ('current','PROPNAME_NAME','=='),
                     ('found','PROPNAME_NAME','=='), ('pItem','PROPNAME_ENABLED','!=')]:
    fc = replace(fc, f'{obj}->second.find({key}) {op} {obj}->second.end()',
                 f'{obj}->second.lookup({key}) {op} nullptr')
fc = replace(fc, 'impl_saveItem(xItem, eType, pItem->second);',
             'impl_saveItem(xItem, eType, pItem->second.snapshot());', 2)
fc = replace(fc, 'const CacheItem & aType = elem.second;', 'const auto& aType = elem.second;')
for prop, dest in [('EXTENSIONS','lExtensions'), ('URLPATTERN','lURLPattern'),
                   ('NAME','sInternalTypeNameCheck'), ('PREFERRED','bPreferred'),
                   ('PREFERREDFILTER','sPrefFilter')]:
    prefix = 'auto ' if prop == 'EXTENSIONS' else ''
    fc = replace(fc, f'''{prefix}it = aType.find(PROPNAME_{prop});
        if (it != aType.end())
            it->second >>= {dest};''', f'''if (auto value = aType.lookup(PROPNAME_{prop}))
            *value >>= {dest};''')
fc = replace(fc, 'aPrefFilter   = pIt2->second;', 'aPrefFilter   = pIt2->second.snapshot();')
fc = replace(fc, 'rLoader   = frameLoader.second;', 'rLoader   = frameLoader.second.edit();')
fc = replace(fc, 'rDefaultLoader = m_lFrameLoaders[sDefaultFrameLoader];',
             'rDefaultLoader = m_lFrameLoaders[sDefaultFrameLoader].edit();')
for name in ['frameLoader', 'contentHandler']:
    fc = replace(fc, f'::comphelper::SequenceAsHashMap lProps({name}.second);',
                 f'const auto& entry = {name}.second;')
fc = replace(fc, 'lProps[PROPNAME_TYPES].get<', 'entry.getValue(PROPNAME_TYPES).get<', 2)
fc = replace(fc, '                    (*pCache)[rItem] = impl_loadItem(xSet, eType, rItem, eOption);',
             '''                    if (eOption == E_READ_STANDARD && (eType == E_TYPE || eType == E_FILTER))
                        (*pCache)[rItem] = impl_standard251(xSet, eType, rItem);
                    else
                        (*pCache)[rItem] = impl_loadItem(xSet, eType, rItem, eOption);''')
# Reuse upstream handling for missing items and provider failures.
anchor = 'CacheItem FilterCache::impl_loadItem('
part = fc[fc.index(anchor):]
access = part[part.index('    css::uno::Reference< css::container::XNameAccess > xItem;'):part.index('    // set too.')]
if access.count('xSet->getByName(sItem)') != 1 or 'eOption' in access:
    raise ValueError(access)
fc = replace(fc, anchor, '''StoredItem251 FilterCache::impl_standard251(
    const css::uno::Reference<css::container::XNameAccess>& xSet,
    EItemType eType, const OUString& sItem)
{
''' + access + '''
    const bool filter = eType == E_FILTER;
    const auto& keys = filter ? m_aStandardProps[E_READ_STANDARD] : m_aTypeProps[E_READ_STANDARD];
    css::uno::Reference<css::beans::XMultiPropertySet> props(xItem, css::uno::UNO_QUERY_THROW);
    auto values = props->getPropertyValues(keys);
    if (values.getLength() != keys.getLength())
        throw css::uno::RuntimeException(u"Unexpected filter property count for "_ustr + sItem);
    css::uno::Any extra;
    if (filter)
    {
        const sal_Int32 last = keys.getLength() - 1;
        assert(keys[last] == PROPNAME_FLAGS);
        css::uno::Sequence<OUString> flags;
        if (values.getConstArray()[last] >>= flags)
            extra <<= static_cast<sal_Int32>(impl_convertFlagNames2FlagField(flags));
    }
    else
        extra <<= sItem;
    return StoredItem251(keys, std::move(values), std::move(extra));
}

''' + anchor)
for path, text in zip(paths, (ih, ic, fh, fc), strict=True):
    path.write_text(text)
