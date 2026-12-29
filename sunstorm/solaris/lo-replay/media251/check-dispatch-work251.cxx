// SPDX-License-Identifier: MPL-2.0
// Host fixtures for methods extracted from the configured source.
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <string>
#include <string_view>
#include <unordered_map>
#include <vector>

using sal_uInt16 = std::uint16_t;
using sal_Int32 = std::int32_t;
using namespace std::literals;

struct OUString : std::u16string
{
    using std::u16string::u16string;
    static inline unsigned slices = 0;
    bool startsWith(const char*) const { return starts_with(u".uno:"); }
    OUString copy(size_t n) const { ++slices; return OUString(data()+n, size()-n); }
    bool equalsIgnoreAsciiCase(std::u16string_view other) const
    {
        auto lower = [](char16_t c) { return c >= 'A' && c <= 'Z' ? c + 32 : c; };
        return std::equal(begin(), end(), other.begin(), other.end(),
                          [&](auto a, auto b) { return lower(a) == lower(b); });
    }
};

enum class SfxGroupId { NONE, Intern, File, Edit, View, Data, Other };
using TranslateId = int;
TranslateId getGidResId(SfxGroupId group) { return int(group); }
OUString SfxResId(int id) { return OUString(1, char16_t(id)); }
#define SAL_WARN_IF(c, ...) assert(!(c))
#define OSL_FAIL(m) assert(false)
struct SfxSlot
{
    int nSlotId;
    SfxGroupId group;
    OUString name;
    SfxGroupId GetGroupId() const { return group; }
    const OUString& GetUnoName() const { return name; }
};
struct SfxInterface
{
    const SfxSlot* pSlots;
    sal_uInt16 nCount;
    const SfxInterface* pGenoType = nullptr;
    sal_uInt16 Count() const { return nCount; }
    const SfxSlot* GetSlot(const OUString&) const;
};
struct SfxSlotPool
{
    explicit SfxSlotPool(SfxSlotPool* parent = nullptr) : _pParentPool(parent) {}
    std::vector<SfxGroupId> _vGroups;
    SfxSlotPool* _pParentPool;
    std::vector<SfxInterface*> _vInterfaces;
    sal_uInt16 _nCurGroup = 0, _nCurInterface = 0, _nCurMsg = 0;
    void RegisterInterface(SfxInterface&);
    OUString SeekGroup(sal_uInt16);
    const SfxSlot* FirstSlot() { return SeekSlot(0); }
    const SfxSlot* SeekSlot(sal_uInt16);
    const SfxSlot* NextSlot();
};

struct SfxItemPropertyMapEntry { std::u16string aName; };
struct SfxItemPropertyMap
{
    std::vector<const SfxItemPropertyMapEntry*> m_aMap;
    const SfxItemPropertyMapEntry* getByName(std::u16string_view) const;
};

enum class SfxItemState { UNKNOWN, DEFAULT, SET, INVALID, DISABLED };
struct SfxPoolItem { int id; };
bool IsInvalidItem(const SfxPoolItem* p) { return p->id == -1; }
bool IsDisabledItem(const SfxPoolItem* p) { return p->id == -2; }
using PoolItemMap = std::unordered_map<sal_uInt16, const SfxPoolItem*>;
using Ids = std::vector<sal_uInt16>;
using Pair = std::pair<sal_uInt16, sal_uInt16>;
struct Ranges : std::vector<Pair>
{
    using std::vector<Pair>::vector;
    sal_Int32 size() const { return std::vector<Pair>::size(); }
    static inline unsigned probes = 0;
    bool doesContainWhich(sal_uInt16 id) const
    {
        ++probes;
        for (auto [lo,hi] : *this)
            if (id >= lo && id <= hi)
                return true;
        return false;
    }
};
struct SfxItemSet
{
    Ranges ranges;
    const SfxItemSet* parent = nullptr;
    Ids* m_pAccessTracker = nullptr;
    bool m_bAccessTrackerIgnore = false;
    PoolItemMap m_aPoolItemMap;
    Ids copied;
    explicit SfxItemSet(Ranges r) : ranges(r) {}
    const Ranges& GetRanges() const { return ranges; }
    const SfxItemSet* GetParent() const { return parent; }
    size_t Count() const { return m_aPoolItemMap.size(); }
    void ClearItem() { m_aPoolItemMap.clear(); }
    bool Put(const SfxItemSet&, bool) { return true; }
    const SfxPoolItem* Put(const SfxPoolItem& item)
    {
        copied.push_back(item.id);
        return &item;
    }
    static SfxItemState GetItemState_ForIter(PoolItemMap::const_iterator, const SfxPoolItem**);
    SfxItemState GetItemState_ForWhichID(SfxItemState, sal_uInt16, bool, const SfxPoolItem**) const;
    bool HasItem(sal_uInt16, const SfxPoolItem**) const;
    bool Set(const SfxItemSet&, bool);
};
struct SfxWhichIter
{
    const SfxItemSet& set;
    Ids ids;
    size_t pos = 0;
    static inline unsigned steps = 0;
    explicit SfxWhichIter(const SfxItemSet& s) : set(s)
    {
        for (auto [lo,hi] : s.ranges)
            for (unsigned i = lo; i <= hi; ++i)
                ids.push_back(i);
    }
    sal_uInt16 FirstWhich() { return ids.empty() ? 0 : ids.front(); }
    sal_uInt16 NextWhich() { ++steps; return ++pos == ids.size() ? 0 : ids[pos]; }
    SfxItemState GetItemState(bool deep, const SfxPoolItem** p)
    {
        return set.GetItemState_ForWhichID(SfxItemState::UNKNOWN, ids.at(pos), deep, p);
    }
};
#include "methods.inc"

using Rows = std::vector<std::vector<int>>;
static Rows enumerate(SfxSlotPool& pool)
{
    Rows rows;
    for (unsigned i = 0; i < pool._vGroups.size(); ++i)
    {
        auto name = pool.SeekGroup(i);
        assert(name.size() == 1 && name[0] == char16_t(pool._vGroups[i]));
        auto& row = rows.emplace_back();
        for (auto slot = pool.FirstSlot(); slot; slot = pool.NextSlot())
        {
            assert(row.size() < 20 && slot->group == pool._vGroups[i]);
            row.push_back(slot->nSlotId);
        }
    }
    return rows;
}

static void groups(bool revised)
{
    using enum SfxGroupId;
    SfxSlot root[] = {{1, File, u"New"}, {2, Intern, u"Private"}, {3, Edit, u"Paste"}, {4, View, u"Zoom"}};
    SfxSlot a[] = {{5, File, u"Save"}, {6, Other, u"Print"}, {9, NONE, u"Zoom"}};
    SfxSlot b[] = {{7, Data, u"Sort"}, {8, Edit, u"Copy"}};
    SfxSlot nullSlot{0, NONE, {}};
    SfxInterface top{root, 4}, first{a, 3, &top}, second{b, 2, &first}, empty{&nullSlot, 1};
    SfxSlotPool parent, child(&parent);
    parent.RegisterInterface(top);
    child.RegisterInterface(empty);
    assert(child._vGroups.empty());
    child.RegisterInterface(first);
    child.RegisterInterface(second);
    auto rows = enumerate(child);
    std::printf("group entries %zu\n", rows.size());
    assert(rows.size() == (revised ? 6 : 10));
    if (revised)
    {
        assert((rows == Rows{{2},{1,5},{3,8},{4},{6},{7}}));
        assert(enumerate(child) == rows && child.SeekGroup(6).empty());
        SfxSlotPool leaf(&child);
        leaf.RegisterInterface(empty);
        SfxSlot extra{10, Edit, u"Undo"};
        SfxInterface last{&extra, 1};
        leaf.RegisterInterface(last);
        assert((enumerate(leaf) == Rows{{2},{1,5},{3,8,10},{4},{6},{7}}));
        // A late group in the parent can have a different position in the child.
        SfxSlotPool p, c(&p);
        p.RegisterInterface(second);
        c.RegisterInterface(first);
        p.RegisterInterface(top);
        c.RegisterInterface(last);
        assert((enumerate(c) == Rows{{2},{7},{8,3,10},{1,5},{6},{4}}));
    }
    assert(second.GetSlot(u".uno:paste") == &root[2]);
    assert(second.GetSlot(u".uno:.uno:Zoom") == &a[2]);
    assert(second.GetSlot(u".uno:.uno:.uno:zoom") == &root[3]);
    assert(second.GetSlot(u"SORT") == b && second.GetSlot(u".UNO:paste") == nullptr);
    assert(!second.GetSlot(u"\u017fort") && !second.GetSlot(u"missing"));
    assert(OUString::slices == (revised ? 0 : 6));
}

static void properties()
{
    std::vector<SfxItemPropertyMapEntry> entries;
    for (const auto& prefix : {u"ParagraphMargin"sv, u""sv, u"\uffff"sv, u"A\0B"sv})
        for (unsigned i = 0; i < 128; ++i)
            entries.push_back({std::u16string(prefix) + char16_t(i)});
    SfxItemPropertyMap props;
    assert(!props.getByName(u""));
    for (const auto& entry : entries)
        props.m_aMap.push_back(&entry);
    std::sort(props.m_aMap.begin(), props.m_aMap.end(), [](auto a,auto b){ return a->aName < b->aName; });
    for (auto p : props.m_aMap)
    {
        assert(props.getByName(p->aName) == p);
        assert(!props.getByName(p->aName + char16_t(0xffff)));
    }
    assert(!props.getByName(u"ParagraphMargin") && !props.getByName(u"\uffff\uffff"));
}

static void items(bool revised)
{
    using enum SfxItemState;
    SfxPoolItem values[] = {{1},{2},{3},{4},{5},{6},{7},{8},{-1},{-2}};
    SfxItemSet base({{1,8}}), source({{1,3},{5,8}}), dest({{2,5},{7,9}});
    for (unsigned i = 1; i <= 8; ++i)
        base.m_aPoolItemMap[i] = &values[i-1];
    source.parent = &base;
    source.m_aPoolItemMap = {{2,&values[8]}, {3,&values[9]}, {7,&values[6]}};
    Ids seen, inherited;
    source.m_pAccessTracker = &seen;
    base.m_pAccessTracker = &inherited;
    assert(dest.Set(source, true));
    assert((dest.copied == Ids{5,7,8}));
    assert((seen == Ids{2,3,5,7,8}) && (inherited == Ids{5,8}));
    for (int id = 1; id <= 9; ++id)
    {
        const SfxPoolItem* p = &values[0];
        bool found = source.HasItem(id, &p);
        assert(found == (id != 2 && id != 3 && id != 9));
        assert(p == (found ? &values[id-1] : nullptr));
    }
    SfxItemSet wide({{1,65535}}), sparse({{1,1},{65535,65535}});
    assert(!sparse.Set(wide,true));
    wide.m_pAccessTracker = &seen;
    seen.clear();
    assert(!sparse.Set(wide,true) && (seen == Ids{1,65535}));
    assert((Ranges::probes == 0) == revised);
    assert((SfxWhichIter::steps == 0) == revised);
    std::printf("range probes %u iterator advances %u\n", Ranges::probes, SfxWhichIter::steps);
    wide.m_aPoolItemMap[1] = &values[0];
    seen.clear();
    wide.m_bAccessTrackerIgnore = true;
    assert(sparse.Set(wide,true) && seen.empty());
    const SfxPoolItem* out = nullptr;
    assert(source.GetItemState_ForWhichID(UNKNOWN, 4, false, &out) == UNKNOWN);
    assert(source.GetItemState_ForWhichID(UNKNOWN, 1, false, &out) == DEFAULT);
    assert(source.GetItemState_ForWhichID(UNKNOWN, 2, true, &out) == INVALID);
    assert(source.GetItemState_ForWhichID(UNKNOWN, 3, true, &out) == DISABLED);
    Ranges::probes = 0;
    assert(source.GetItemState_ForWhichID(UNKNOWN, 1, true, &out) == SET && out == values);
    assert(Ranges::probes == (revised ? 0u : 1u));
    SfxItemSet sheet({{1,65535}}), format({{1,65535}}), style({{1,65535}});
    SfxPoolItem high{65535}, mid{500};
    format.parent = &style;
    style.m_aPoolItemMap = {{500,&mid},{65535,&high},{1,&values[0]}};
    format.m_aPoolItemMap = {{500,&values[8]}, {7,&values[6]}};
    assert(sheet.Set(format,true));
    assert((sheet.copied == Ids{1,7,65535}));
    SfxItemSet block({{1,50}});
    inherited.clear();
    style.m_pAccessTracker = &inherited;
    assert(block.Set(format,true));
    assert((block.copied == Ids{1,7}));
    assert(inherited.size() == 49 && inherited.front() == 1 && inherited.back() == 50);
    style.m_pAccessTracker = nullptr;
    for (unsigned n = 2; n <= 8; ++n)
        style.m_aPoolItemMap[n] = &values[n-1];
    block.copied.clear();
    assert(block.Set(format,true));
    assert((block.copied == Ids{1,2,3,4,5,6,7,8}));
    // Exercise both map paths, including an empty intermediate set,
    // missing ranges, a tracked gap and propagation of unusual states.
    for (unsigned count = 0; count <= 8; ++count)
    {
        SfxItemSet leaf({{1,3},{5,8}}), middle({{4,4}}), root({{1,8}});
        leaf.parent = &middle;
        middle.parent = &root;
        root.m_aPoolItemMap = base.m_aPoolItemMap;
        for (unsigned i = 1; i <= count; ++i)
            leaf.m_aPoolItemMap[i] = &values[i == 2 ? 8 : i == 3 ? 9 : i-1];
        for (bool deep : {false,true})
        for (auto state : {UNKNOWN,DEFAULT,INVALID,DISABLED,SET})
        for (sal_uInt16 id = 1; id <= 9; ++id)
        {
            Ids a,b,c;
            leaf.m_pAccessTracker = &a;
            middle.m_pAccessTracker = &b;
            root.m_pAccessTracker = &c;
            const bool local = id <= count;
            const bool inRange = id <= 8 && id != 4;
            const bool parent = deep && !local && (state == UNKNOWN || state == DEFAULT || inRange);
            const bool inheritedItem = parent && id <= 8;
            auto expected = local ? (id == 2 ? INVALID : id == 3 ? DISABLED : SET)
                          : inheritedItem ? SET : inRange ? DEFAULT : state;
            out = &values[9];
            assert(leaf.GetItemState_ForWhichID(state,id,deep,&out) == expected);
            assert(out == ((local || inheritedItem) && expected == SET ? &values[id-1] : &values[9]));
            assert(leaf.GetItemState_ForWhichID(state,id,deep,nullptr) == expected);
            assert(a == Ids{id} && b == (parent ? a : Ids{}) && c == b);
        }
    }
}

int main(int argc, char** argv)
{
    assert(argc == 2);
    bool revised = std::string_view(argv[1]) == "new";
    groups(revised);
    properties();
    items(revised);
}
