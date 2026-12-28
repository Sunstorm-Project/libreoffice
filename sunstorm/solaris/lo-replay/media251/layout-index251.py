# SPDX-License-Identifier: MPL-2.0
"""Index stable VCL layout list nodes without duplicating their keys."""
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory


def compact(source):
    def change(a,b,count=1):
        nonlocal source
        if source.count(a)!=count:
            raise ValueError(('review layout index',a))
        source = source.replace(a,b)
    change('#include <list>', '#include <list>\n#include <functional>\n#include <type_traits>\n#include <utility>')
    change('    typedef typename list_t::const_iterator list_const_iterator_t;', '''
    typedef typename list_t::const_iterator list_const_iterator_t;
    // Only the two private layout costs provide keyBytes. std::list
    // splice preserves references, and the index is erased first.
    static constexpr bool indexed251 = requires(const Key& k) { ValueSize::keyBytes(k); };
    using IndexKey251 = std::conditional_t<indexed251, std::reference_wrapper<const Key>, Key>;
''')
    for prefix in ('std::pmr::','std::'):
        old = f'    typedef {prefix}unordered_map<Key, list_iterator_t, KeyHash, KeyEqual> map_t;'
        change(old,old.replace(' map_t;', ' OriginalMap251;')+'\n'+
               old.replace('map<Key,','map<IndexKey251,'))
    change('    map_t mLruMap;', '''    static_assert(sizeof(map_t) == sizeof(OriginalMap251));
    static_assert(alignof(map_t) == alignof(OriginalMap251));
    map_t mLruMap;''')
    change('    lru_map(size_t nMaxSize)\n','''    // A shallow copy would point back into the source list.
    lru_map(const lru_map&) requires (!indexed251) = default;
    lru_map& operator=(const lru_map&) requires (!indexed251) = default;

    lru_map(size_t nMaxSize)
''')
    for arg in ('rPair','std::move(rPair)'):
        old = '''            addSize(rPair.first, rPair.second);
            // add to front of the list
            mLruList.push_front('''+arg+''');
            // add the list position (iterator) to the map
            auto it = mLruList.begin();
            mLruMap[it->first] = it;
            checkLRUItemInsert();'''
        change(old,'''            if constexpr (indexed251)
                addIndexed251('''+arg+''');
            else
            {
'''+ '\n'.join('    '+line for line in old.splitlines())+'''
            }''')
    change('    void removeOldestItem()', '''    template<typename Pair> void addIndexed251(Pair&& item, size_t charge = 0)
    {
        mLruList.push_front(std::forward<Pair>(item));
        auto it = mLruList.begin();
        try
        {
            mLruMap.emplace(std::cref(it->first), it);
        }
        catch (...)
        {
            mLruList.pop_front();
            throw;
        }
        // Preserve the control's admission charges, including failures.
        if (charge)
            this->mCurrentSize += charge;
        else
            addSize(it->first, it->second);
        checkLRUItemInsert();
    }

    void removeOldestItem()''')
    change('    void insert(key_value_pair_t&& rPair)', """
    // Layout callers have independent storage for a result that cannot
    // fit. In that case leave both the input and the entire LRU intact.
    bool admitLayout251(key_value_pair_t&& item) requires (indexed251)
    {
        auto old = mLruMap.find(item.first);
        const Key& stored = old == mLruMap.end() ? item.first : old->second->first;
        size_t keys = keyBytes(stored);
        size_t value = ValueSize()(item.second);
        if (keys > mMaxSize || value > mMaxSize - keys)
            return false;
        if (old == mLruMap.end())
            addIndexed251(std::move(item), keys + value);
        else
            insert(std::move(item));
        return true;
    }

    void insert(key_value_pair_t&& rPair)""")
    for anchor in ('mLruMap.erase(mLruList.back().first);','mLruMap.erase(it->first);',
                   'mLruMap.clear();','map_t(mLruMap.get_allocator()).swap(mLruMap);'):
        if source.count(anchor)!=1:
            raise ValueError(('review index lifetime',anchor))
    return source


def glyphs(source):
    # The lookup key is consumed on both insertion paths. Validate the
    # newly installed key in the debug build, never the moved-from one.
    for old,new in [
        ('    const CachedGlyphsKey key(outputDevice, text, nIndex, nLen, nLogicWidth);',
         '    CachedGlyphsKey key(outputDevice, text, nIndex, nLen, nLogicWidth);'),
        ('std::make_pair(key, std::move(glyphs))','std::make_pair(std::move(key), std::move(glyphs))'),
        ('std::make_pair(key, SalLayoutGlyphs())','std::make_pair(std::move(key), SalLayoutGlyphs())'),
        ('assert(mCachedGlyphs.find(key)','assert(mCachedGlyphs.find(mCachedGlyphs.begin()->first)'),
        ('Both the LRU list and its lookup map own a key. Cached failures\n    // retain both keys even when they have no glyph implementation.',
         'Keep the original two-key admission charge to avoid increasing\n    // the number of retained layouts when the second copy disappears.')]:
        if source.count(old)!=1:
            raise ValueError(('review glyph insertion',old))
        source = source.replace(old,new)
    # Whole and partial queries use the same device and text. Mix the
    # range separately so a temporary lookup can reuse that snapshot.
    marker = 'const SalLayoutGlyphs* SalLayoutGlyphsCache::GetLayoutGlyphs('
    if source.count(marker)!=2:
        raise ValueError('review layout overloads')
    source = source.replace(marker, """static size_t rangeHash251(sal_Int32 index, sal_Int32 len)
{
    size_t result = 0;
    o3tl::hash_combine(result, index);
    o3tl::hash_combine(result, len);
    return result;
}

"""+marker, 1)
    # A successful subset or over-budget result occupies the same
    # temporary slot. The existing entry guard invalidates it on a
    # different request, including a change of device or font.
    for old,new in [
        ("""void SalLayoutGlyphsCache::clear()
{""", """namespace {
struct LayoutOwner251
{
    // Keep the public cache ABI unchanged. The singleton owns the
    // transient draw result alongside its cache, never a second context.
    SalLayoutGlyphsCache cache;
    std::optional<SalLayoutGlyphs> slice;
    static inline LayoutOwner251* active = nullptr;

    explicit LayoutOwner251(int capacity) : cache(capacity) { active = this; }
    ~LayoutOwner251() { active = nullptr; }

    static void releaseSlice(const SalLayoutGlyphsCache* owner)
    {
        if (active && owner == &active->cache)
            active->slice.reset();
    }
};
}

void SalLayoutGlyphsCache::clear()
{
    LayoutOwner251::releaseSlice(this);"""),
        ('static tools::DeleteOnDeinit<SalLayoutGlyphsCache> cache(',
         'static tools::DeleteOnDeinit<LayoutOwner251> cache('),
        ('    return cache.get();',
         """    auto* owner = cache.get();
    return owner ? &owner->cache : nullptr;"""),
        ("""    if (nLen == 0)
        return nullptr;
    CachedGlyphsKey key""",
         """    LayoutOwner251::releaseSlice(this);
    if (nLen == 0)
        return nullptr;
    CachedGlyphsKey key"""),
        ("""        mLastTemporaryKey.reset();
        mLastTemporaryGlyphs = makeGlyphsSubset(*pWholeGlyphs, outputDevice, text, nDrawMinCharPos,
                                                nDrawEndCharPos - nDrawMinCharPos);
        if (mLastTemporaryGlyphs.IsValid())
        {
            return &mLastTemporaryGlyphs;
        }""",
         """        // A range derived from a keyed temporary must not consume
        // its source. Writer requests adjacent slices of that context.
        auto* owner = LayoutOwner251::active;
        const bool keep = pWholeGlyphs == &mLastTemporaryGlyphs && mLastTemporaryKey
                          && owner && this == &owner->cache;
        auto& result = keep ? owner->slice.emplace() : mLastTemporaryGlyphs;
        if (!keep)
            mLastTemporaryKey.reset();
        result = makeGlyphsSubset(*pWholeGlyphs, outputDevice, text, nDrawMinCharPos,
                                  nDrawEndCharPos - nDrawMinCharPos);
        if (result.IsValid())
            return &result;"""),
        ("""    o3tl::hash_combine(hashValue, index);
    o3tl::hash_combine(hashValue, len);
""", ""),
        ('    o3tl::hash_combine(hashValue, outputDevice->GetFont().GetFamilyType());',
         """    o3tl::hash_combine(hashValue, outputDevice->GetFont().GetFamilyType());
    hashValue ^= rangeHash251(index, len);"""),
        ("""        const CachedGlyphsKey keyWhole(outputDevice, text, 0, text.getLength(), nLogicWidth);
        GlyphsCache::const_iterator itWhole = mCachedGlyphs.find(keyWhole);""",
         """        // Only the local probe changes. The index owns its original key.
        const auto saved = key.hashValue;
        key.hashValue ^= rangeHash251(nIndex, nLen) ^ rangeHash251(0, text.getLength());
        key.index = 0;
        key.len = text.getLength();
        GlyphsCache::const_iterator itWhole = mCachedGlyphs.find(key);
        key.index = nIndex;
        key.len = nLen;
        key.hashValue = saved;"""),
        ("""        if (mLastTemporaryKey.has_value() && mLastTemporaryKey == key)
            return &mLastTemporaryGlyphs;
""", ""),
        ("    // SalLayoutGlyphsImpl::cloneCharRange() requires BiDiStrong, so if not set, do not even try.",
         """    if (mLastTemporaryKey)
        return &mLastTemporaryGlyphs;
    // SalLayoutGlyphsImpl::cloneCharRange() requires BiDiStrong, so if not set, do not even try."""),
        ('!(outputDevice->GetLayoutMode() & vcl::text::ComplexTextLayoutFlags::BiDiStrong)',
         '!(key.layoutMode & vcl::text::ComplexTextLayoutFlags::BiDiStrong)'),
        ('            mCachedGlyphs.insert(std::make_pair(std::move(key), std::move(glyphs)));',
         """            auto entry = std::make_pair(std::move(key), std::move(glyphs));
            if (!mCachedGlyphs.admitLayout251(std::move(entry)))
            {
                mLastTemporaryGlyphs = std::move(entry.second);
                mLastTemporaryKey = std::move(entry.first);
                return &mLastTemporaryGlyphs;
            }"""),
        ('mCachedGlyphs.insert(std::make_pair(std::move(key), SalLayoutGlyphs()));',
         'mCachedGlyphs.admitLayout251(std::make_pair(std::move(key), SalLayoutGlyphs()));')]:
        if source.count(old)!=1:
            raise ValueError(('review glyph cache lifetime',old))
        source = source.replace(old,new)
    return source


def install(root,generated,budget,font,trial):
    layout = font['layout']((root/budget['glyphs']).read_text())
    hdr = generated/budget['glyph_header']
    hdr.parent.mkdir(parents=True,exist_ok=True)
    hdr.write_bytes((root/budget['glyph_header']).read_bytes())
    (generated/'impglyphitem.cxx').write_text(glyphs(layout) if trial else layout)
    header = generated/budget['lru']
    raw = (root/budget['lru']).read_text()
    indexed = compact(raw)
    if header.read_text() not in (raw,indexed):
        raise ValueError('unexpected cache header')
    header.write_text(indexed if trial else raw)


def control(src,generated,recipes):
    # Profile 508 archived this source and header separately from script runs.
    budget = runpy.run_path(str(recipes.parent/'cache-budget.py'))
    font = runpy.run_path(str(recipes.parent/'font-demand.py'))
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for k in ('schema','runs','fonts','glyphs','lru','glyph_header'):
            name = budget[k]
            (root/name).parent.mkdir(parents=True,exist_ok=True)
            (root/name).write_bytes((src/name).read_bytes())
        budget['adapt'](root)
        install(root,generated,budget,font,False)
