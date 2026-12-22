# SPDX-License-Identifier: MPL-2.0
"""Keep both attribute directories available and construct default values on demand."""
from pathlib import Path
import re
import sys

drawing = Path('svx/source/svdraw/svdattr.cxx')
pool = Path('svl/source/items/itempool.cxx')
editor = Path('editeng/source/editeng/eerdll.cxx')
fonts = Path('editeng/source/items/textitem.cxx')
units = (drawing, pool, editor, fonts)
owner = 'static ItemInfoPackage& getItemInfoPackageSdr()'
edit_owner = 'ItemInfoPackage& getItemInfoPackageEditEngine()'
dynamic = {'XATTRSET_FILL', 'XATTRSET_LINE', 'XATTR_FILLBITMAP'}
borders = {'SDRATTR_TABLE_BORDER', 'SDRATTR_TABLE_BORDER_INNER'}
faces = ['EE_CHAR_FONTINFO', 'EE_CHAR_FONTINFO_CJK', 'EE_CHAR_FONTINFO_CTL']
font_decl = 'void sstDefaultFont251(SvxFontItem& item, sal_uInt16 n)'


def change(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review pool adapter at '+old)
    return text.replace(old, new)


def rows(text, edit=False):
    name = 'EditEngine' if edit else 'Sdr'
    prefix = 'EE_ITEMS' if edit else 'SDRATTR'
    start = text.index(f'        ItemInfoArray{name} maItemInfos {{{{')
    end = text.index('        }};', start)
    records = []
    for line in text[start:end].splitlines()[1:]:
        if not line.strip() or line.lstrip().startswith('//'):
            continue
        match = re.fullmatch(r' +\{ ([A-Z0-9_]+), (new .+|nullptr), ([A-Z0-9_]+), '
                             r'(SFX_ITEMINFOFLAG_NONE|SFX_ITEMINFOFLAG_SUPPORT_SURROGATE) +\},?', line)
        if not match:
            raise ValueError('review item '+line)
        records.append(match.groups())
    empty = set(faces) | {'EE_PARA_NUMBULLET', 'EE_PARA_BULLET'} if edit else dynamic | borders
    if (len(records) != (61 if edit else 254) or len({r[0] for r in records}) != len(records) or
            {k for k,v,_,_ in records if v=='nullptr'} != empty):
        raise ValueError('review metadata or pool-dependent defaults')
    start = text.index(f'        typedef std::array<ItemInfoStatic, {prefix}_END - {prefix}_START + 1> ItemInfoArray{name};')
    return start, end+len('        }};'), records


def font_selector(text):
    # Reuse the exact type, language and device flags at each original index.
    signature = 'void GetDefaultFonts( SvxFontItem& rLatin, SvxFontItem& rAsian, SvxFontItem& rComplex )'
    start = text.index(signature)
    end = text.index('\n}', start)+2
    body = text[start:end]
    if re.findall(r'DefaultFontType::(\w+), (LANGUAGE_\w+)', body) != [
            ('LATIN_TEXT', 'LANGUAGE_ENGLISH_US'), ('CJK_TEXT', 'LANGUAGE_ENGLISH_US'),
            ('CTL_TEXT', 'LANGUAGE_ARABIC_SAUDI_ARABIA')]:
        raise ValueError('review default font order')
    selected = change(body, signature, font_decl)
    selected = change(selected, '''    SvxFontItem* aItemArr[ nItemCnt ] = { &rLatin, &rAsian, &rComplex };

    for ( sal_uInt16 n = 0; n < nItemCnt; ++n )''', '''    assert(n < nItemCnt);''')
    selected = change(selected, 'SvxFontItem* pItem = aItemArr[ n ];', 'SvxFontItem* pItem = &item;')
    return text[:start]+font_decl+';\n'+selected+'\n\n'+signature+'''
{
    sstDefaultFont251(rLatin, 0);
    sstDefaultFont251(rAsian, 1);
    sstDefaultFont251(rComplex, 2);
}'''+text[end:]


def edit_constructors(text, items):
    # Leave the per-pool SvxNumBulletItem in getItemInfo.
    begin = text.index('            // on-demand (but only once) as static defaults')
    end = text.index('        }\n\n        virtual size_t size()', begin)
    original = text[begin:end]
    if (original.count('new ') != 4 or original.count('setItemAtItemInfoStatic(') != 4
            or 'new SvxBulletItem(EE_PARA_BULLET)' not in original
            or 'GetDefaultFonts(*pFont, *pFontCJK, *pFontCTL);' not in original):
        raise ValueError('review device-dependent defaults')
    extra = {'EE_PARA_BULLET': 'new SvxBulletItem(EE_PARA_BULLET)'}
    for n, (key, var) in enumerate(zip(faces, ['pFont', 'pFontCJK', 'pFontCTL'])):
        if (f'{var}(new SvxFontItem({key}))' not in original or
                f'setItemAtItemInfoStatic({var}, maItemInfos[{key} - EE_ITEMS_START]);' not in original):
            raise ValueError('review font initialization')
        extra[key] = f'font({key}, {n})'
    return text[:begin]+text[end:], [(k,extra.get(k,v),s,f) for k,v,s,f in items]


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


def package(text, api, edit):
    prefix = 'EE_ITEMS' if edit else 'SDRATTR'
    kind = 'EditEngine' if edit else 'Sdr'
    signature = edit_owner if edit else owner
    start, end, items = rows(text, edit)
    if edit:
        text, items = edit_constructors(text, items)
    table = '\n'.join(f'                {{ {key}, {slot}, {flag} }},'
                      for key,_,slot,flag in items)
    build = factories(items)
    text = text[:start]+'        std::vector<ItemInfoStatic> maItemInfos;'+text[end:]
    ctor = f'        ItemInfoPackage{kind}()\n        {{\n'
    setup = '''            static constexpr struct { sal_uInt16 id, slot, flags; } items[] = {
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
'''
    text = change(text, ctor, ctor+setup.replace('SDRATTR', prefix))
    text = change(text, signature, '''#include <atomic>
#include <type_traits>
#include <mutex>
#include <vector>
#include <cstdlib>
#include <cstdio>

'''+(font_decl+';\n' if edit else '')+api+''' void sstItemDefaults251(bool, ItemInfoPackage*, const ItemInfoStatic*);

'''+signature)
    marker = '        virtual const ItemInfoStatic& getItemInfoStatic(size_t nIndex) const override'
    helpers = '''        std::atomic<bool> ready[SDRATTR_END - SDRATTR_START + 1]{};
'''+('''        // VCL font selection and bullet construction can reenter the UI.
        // Use its recursive lock for first construction in this package.
        static SfxPoolItem* font(decltype(EE_CHAR_FONTINFO) id, sal_uInt16 n)
        {
            auto value = std::make_unique<SvxFontItem>(id);
            sstDefaultFont251(*value, n);
            return value.release();
        }
''' if edit else '        std::recursive_mutex lock;\n')+'''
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
    helpers = helpers.replace('SDRATTR', prefix)
    if edit:
        helpers = change(helpers, 'std::scoped_lock guard(lock);', 'SolarMutexGuard guard;')
    text = change(text, marker, helpers+marker)
    label = 'editdefaults251' if edit else 'drawing251'
    slot = 'true' if edit else 'false'
    trailer = '''            sstItemDefaults251('''+slot+''', this, maItemInfos.data());
        }

        ~ItemInfoPackage'''+kind+'''() override
        {
            sstItemDefaults251('''+slot+''', nullptr, nullptr);
            const char* marks = std::getenv("SST251_PHASE_MARKS");
            if (marks && marks[0] == '1' && !marks[1])
                std::fprintf(stderr, "'''+label+''' created=%u possible='''+str(60 if edit else 249)+'''\\n", created);
        }

        virtual size_t size() const override'''
    text = change(text, '        }\n\n        virtual size_t size() const override', trailer)
    text = change(text, '''            // return immediately if we have the static entry and Item
            if (nullptr != rRetval.getItem())
                return rRetval;

''','')
    # Publish the owner only once, including across concurrent initial loads.
    return change(text, '''    static std::unique_ptr<ItemInfoPackageSdr> g_aItemInfoPackageSdr;
    if (!g_aItemInfoPackageSdr)
        g_aItemInfoPackageSdr.reset(new ItemInfoPackageSdr);
    return *g_aItemInfoPackageSdr;'''.replace('Sdr', kind),'''    static ItemInfoPackageSdr package;
    return package;'''.replace('Sdr', kind))


def svl(text, api):
    key = 'const SlotIDToWhichIDMap& ItemInfoPackage::getSlotIDToWhichIDMap() const'
    code = '''#include <atomic>
#include <cstdlib>
#include <cstdio>

// Static entries remain at stable addresses. Check both the index and
// address so other packages, per-pool values and overrides stay independent.
namespace {
struct DefaultPackage251 {
    std::atomic<const ItemInfoStatic*> entries{};
    std::atomic<bool> registered{};
    ItemInfoPackage* owner = nullptr;
    size_t count = 0;

    ItemInfoPackage* find(const ItemInfo* info) const
    {
        auto* first = entries.load(std::memory_order_acquire);
        if (!first)
            return nullptr;
        const size_t i = size_t(info->getWhich()) - first->getWhich();
        return i < count && first + i == info ? owner : nullptr;
    }
};
DefaultPackage251 drawing251, edit251;

ItemInfoPackage* staticOwner251(const ItemInfo* info)
{
    if (auto* owner = drawing251.find(info))
        return owner;
    return edit251.find(info);
}

const SfxPoolItem* poolValue251(const ItemInfo* info, size_t index)
{
    if (auto* owner = staticOwner251(info))
        return owner->getExistingItemInfo(index).getItem();
    return info->getItem();
}
}

'''+api+''' void sstItemDefaults251(bool edit, ItemInfoPackage* owner, const ItemInfoStatic* entries)
{
    auto& slot = edit ? edit251 : drawing251;
    if (owner)
        slot.registered.store(true, std::memory_order_relaxed);
    slot.count = owner ? owner->size() : 0;
    slot.owner = owner;
    slot.entries.store(entries, std::memory_order_release);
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
                if (!drawing251.registered.load(std::memory_order_relaxed))
                    std::fputs("drawing251 unregistered possible=249\n", stderr);
                if (!edit251.registered.load(std::memory_order_relaxed))
                    std::fputs("editdefaults251 unregistered possible=60\n", stderr);
            }) == 0;
        return false;
    }();
    (void)marked;
''' + assertion)
    text = change(text, '        if (nullptr != rItemInfo.getItem())',
                  '        if (staticOwner251(&rItemInfo) || nullptr != rItemInfo.getItem())')
    text = change(text, '''    const SfxPoolItem* pItem(pInfo->getItem());
    assert(nullptr != pItem && "ITEM: Missing Item in ItemInfo (!)");''',
                  '''    if (staticOwner251(pInfo))
        return pInfo;
    const SfxPoolItem* pItem(pInfo->getItem());
    assert(nullptr != pItem && "ITEM: Missing Item in ItemInfo (!)");''')
    text = change(text, '        if (rInfo->getItem()->isDynamicDefault())',
                  '''        if (staticOwner251(rInfo))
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
    edits = {drawing: package((src/drawing).read_text(), api, False),
             editor: package((src/editor).read_text(), api, True),
             fonts: font_selector((src/fonts).read_text()),
             pool: svl((src/pool).read_text(), api)}
    for unit, content in edits.items():
        (out/unit).parent.mkdir(parents=True,exist_ok=True)
        with (out/unit).open('w' if src==out else 'x') as target:
            target.write(content)


if __name__=='__main__':
    root=Path(sys.argv[1])
    apply(root,root)
