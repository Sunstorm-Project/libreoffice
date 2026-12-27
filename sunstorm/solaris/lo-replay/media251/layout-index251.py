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
    change('    void removeOldestItem()', '''    template<typename Pair> void addIndexed251(Pair&& item)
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
        addSize(it->first, it->second);
        checkLRUItemInsert();
    }

    void removeOldestItem()''')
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
