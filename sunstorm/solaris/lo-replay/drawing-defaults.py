# SPDX-License-Identifier: MPL-2.0
"""Keep static drawing metadata in the pool and construct its values on demand."""
from pathlib import Path
import re
import sys

drawing = Path('svx/source/svdraw/svdattr.cxx')
pool = Path('svl/source/items/itempool.cxx')
units = (drawing, pool)
owner = 'static ItemInfoPackage& getItemInfoPackageSdr()'
dynamic = {'XATTRSET_FILL', 'XATTRSET_LINE', 'XATTR_FILLBITMAP'}
borders = {'SDRATTR_TABLE_BORDER', 'SDRATTR_TABLE_BORDER_INNER'}


def change(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review pool adapter at '+old)
    return text.replace(old, new)


def rows(text):
    start = text.index('        ItemInfoArraySdr maItemInfos {{')
    end = text.index('        }};', start)
    records = []
    for line in text[start:end].splitlines()[2:]:
        if not line.strip():
            continue
        match = re.fullmatch(r' +\{ ([A-Z0-9_]+), (new .+|nullptr), ([A-Z0-9_]+), '
                             r'(SFX_ITEMINFOFLAG_NONE|SFX_ITEMINFOFLAG_SUPPORT_SURROGATE) \},?', line)
        if not match:
            raise ValueError('review drawing item '+line)
        records.append(match.groups())
    if (len(records) != 254 or len({r[0] for r in records}) != len(records) or
            {k for k,v,_,_ in records if v=='nullptr'} != dynamic | borders):
        raise ValueError('review drawing metadata or pool-dependent defaults')
    start = text.index('        typedef std::array<ItemInfoStatic, SDRATTR_END - SDRATTR_START + 1> ItemInfoArraySdr;')
    return start, end+len('        }};'), records


def factories(items):
    # Keep identical constructors together. Rebuild the typed Which ID only
    # for groups whose sole difference was the current ID.
    groups = {}
    for key, value, _, _ in items:
        if value == 'nullptr':
            continue
        pattern = re.sub(r'\b'+key+r'\b', '@', value)
        groups.setdefault(pattern, []).append((key,value))
    cases = []
    for pattern, entries in groups.items():
        first, call = entries[0]
        cases.extend('                case '+key+':' for key, _ in entries)
        if len(entries) > 1 and '@' in pattern:
            for key, _ in entries[1:]:
                cases.append('                    static_assert(std::is_same_v<decltype('
                             +first+'), decltype('+key+')>);')
            call = pattern.replace('@','std::remove_cv_t<decltype('+first+')>(which)')
        cases.append('                    return '+call+';')
    return '\n'.join(cases)


def draw(text, api):
    start, end, items = rows(text)
    table = '\n'.join(f'                {{ {key}, {slot}, {flag} }},'
                      for key,_,slot,flag in items)
    build = factories(items)
    text = text[:start]+'        std::vector<ItemInfoStatic> maItemInfos;'+text[end:]
    ctor = '        ItemInfoPackageSdr()\n        {\n'
    text = change(text, ctor, ctor+'''            static constexpr struct { sal_uInt16 id, slot, flags; } items[] = {
'''+table+'''
            };
            static_assert(std::size(items) == SDRATTR_END - SDRATTR_START + 1);
            maItemInfos.reserve(std::size(items));
            for (const auto& item : items)
            {
                if (item.id != SDRATTR_START + maItemInfos.size())
                    std::abort();
                maItemInfos.emplace_back(item.id, nullptr, item.slot, item.flags);
            }
''')
    text = change(text, owner, '''#include <atomic>
#include <type_traits>
#include <mutex>
#include <vector>
#include <cstdlib>
#include <cstdio>

'''+api+''' void sstDrawingDefaults251(ItemInfoPackage*, const ItemInfoStatic*);

'''+owner)
    marker = '        virtual const ItemInfoStatic& getItemInfoStatic(size_t nIndex) const override'
    helpers = '''        std::atomic<bool> ready[SDRATTR_END - SDRATTR_START + 1]{};
        std::recursive_mutex lock;
        unsigned created = 0;

        static SfxPoolItem* create(sal_uInt16 which)
        {
            switch (which)
            {
'''+build+'''
                default: std::abort();
            }
        }

        const ItemInfo& getExistingItemInfo(size_t index) override
        {
            auto& entry = maItemInfos[index];
            if (!ready[index].load(std::memory_order_acquire))
            {
                std::scoped_lock guard(lock);
                if (!entry.getItem())
                {
                    setItemAtItemInfoStatic(create(entry.getWhich()), entry);
                    ++created;
                }
                ready[index].store(true, std::memory_order_release);
            }
            return entry;
        }

'''
    text = change(text, marker, helpers+marker)
    text = change(text, '''        }

        virtual size_t size() const override''','''            sstDrawingDefaults251(this, maItemInfos.data());
        }

        ~ItemInfoPackageSdr() override
        {
            sstDrawingDefaults251(nullptr, nullptr);
            const char* marks = std::getenv("SST251_PHASE_MARKS");
            if (marks && marks[0] == '1' && !marks[1])
                std::fprintf(stderr, "drawing251 created=%u possible=249\\n", created);
        }

        virtual size_t size() const override''')
    text = change(text, '''            // return immediately if we have the static entry and Item
            if (nullptr != rRetval.getItem())
                return rRetval;

''','')
    # Publish the owner only once, including across concurrent initial loads.
    return change(text, '''    static std::unique_ptr<ItemInfoPackageSdr> g_aItemInfoPackageSdr;
    if (!g_aItemInfoPackageSdr)
        g_aItemInfoPackageSdr.reset(new ItemInfoPackageSdr);
    return *g_aItemInfoPackageSdr;''','''    static ItemInfoPackageSdr package;
    return package;''')


def svl(text, api):
    key = 'const SlotIDToWhichIDMap& ItemInfoPackage::getSlotIDToWhichIDMap() const'
    code = '''#include <atomic>
#include <cstdlib>
#include <cstdio>

// One immutable static array for the process. Match the address as well
// as the ID so dynamic, overridden and other packages' items stay distinct.
namespace {
std::atomic<const ItemInfoStatic*> drawingEntries251{};
ItemInfoPackage* drawingOwner251 = nullptr;
std::atomic<bool> drawingRegistered251{};
size_t drawingCount251 = 0;
bool drawingStatic251(const ItemInfo* info)
{
    const auto* first = drawingEntries251.load(std::memory_order_acquire);
    if (!first)
        return false;
    const size_t index = size_t(info->getWhich()) - first->getWhich();
    return index < drawingCount251 && first + index == info;
}

const SfxPoolItem* poolValue251(const ItemInfo* info, size_t index)
{
    if (drawingStatic251(info))
        return drawingOwner251->getExistingItemInfo(index).getItem();
    return info->getItem();
}
}

'''+api+''' void sstDrawingDefaults251(ItemInfoPackage* owner, const ItemInfoStatic* entries)
{
    if (owner)
        drawingRegistered251.store(true, std::memory_order_relaxed);
    drawingCount251 = owner ? owner->size() : 0;
    drawingOwner251 = owner;
    drawingEntries251.store(entries, std::memory_order_release);
}

'''
    text = change(text, key, code+key)
    # The drawing package itself is optional. Arm the negative observation
    # on the first item pool without touching the package or its factory.
    assertion = '    assert(maItemInfos.empty() && "ITEM: registering more than one ItemInfoPackage per Pool is not allowed (!)");'
    text = change(text, assertion, r'''    static const bool marked = [] {
        const char* marks = std::getenv("SST251_PHASE_MARKS");
        if (marks && marks[0] == '1' && !marks[1])
            return std::atexit([] {
                if (!drawingRegistered251.load(std::memory_order_relaxed))
                    std::fputs("drawing251 unregistered possible=249\n", stderr);
            }) == 0;
        return false;
    }();
    (void)marked;
''' + assertion)
    text = change(text, '        if (nullptr != rItemInfo.getItem())',
                  '        if (drawingStatic251(&rItemInfo) || nullptr != rItemInfo.getItem())')
    text = change(text, '''    const SfxPoolItem* pItem(pInfo->getItem());
    assert(nullptr != pItem && "ITEM: Missing Item in ItemInfo (!)");''',
                  '''    if (drawingStatic251(pInfo))
        return pInfo;
    const SfxPoolItem* pItem(pInfo->getItem());
    assert(nullptr != pItem && "ITEM: Missing Item in ItemInfo (!)");''')
    text = change(text, '        if (rInfo->getItem()->isDynamicDefault())',
                  '''        if (drawingStatic251(rInfo))
            continue;
        if (rInfo->getItem()->isDynamicDefault())''')
    for method in ('GetUserOrPoolDefaultItem', 'GetPoolDefaultItem'):
        start = text.index('SfxItemPool::'+method+'(')
        end = text.index('\n}', start)
        text = text[:start]+change(text[start:end], 'pItem(pInfo->getItem())',
                                  'pItem(poolValue251(pInfo, nIndex))')+text[end:]
    return change(text, 'return aHit->second->getItem();',
                  'return poolValue251(aHit->second, nIndex);')


def apply(src, out):
    api = 'SVL_DLLPUBLIC' if src == out else '__attribute__((visibility("hidden")))'
    edits = {drawing: draw((src/drawing).read_text(), api), pool: svl((src/pool).read_text(), api)}
    for unit, content in edits.items():
        (out/unit).parent.mkdir(parents=True,exist_ok=True)
        with (out/unit).open('w' if src==out else 'x') as target:
            target.write(content)


if __name__=='__main__':
    root=Path(sys.argv[1])
    apply(root,root)
