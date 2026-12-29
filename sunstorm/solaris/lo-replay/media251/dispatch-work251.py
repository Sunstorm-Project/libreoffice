# SPDX-License-Identifier: MPL-2.0
"""Reduce shared command and formatting work on the SS2 desktop."""
from hashlib import sha256
from pathlib import Path

# These replace method bodies in the pinned upstream revision. Stop for
# review if a body changes, even when its signature still matches.
def body(text, signature):
    if text.count(signature) != 1:
        raise ValueError(('review lookup signature', signature))
    begin = text.index('\n{\n', text.index(signature)) + 3
    return text[begin:text.index('\n}', begin)]


def replace(text, signature, digest, code):
    previous = body(text, signature)
    if sha256(previous.encode()).hexdigest() != digest or text.count(previous) != 1:
        raise ValueError(('review lookup body', signature))
    return text.replace(previous, code.strip('\n'))


def groups(text):
    signature = 'void SfxSlotPool::RegisterInterface('
    prefix = body(text, signature).split('    // possibly add Interface-id')[0]
    text = replace(text, signature, '3cd621e5432d8bd82a3e8549e682fa4ab99073f7866cb176ac89c675fbb7dbe6', prefix + """    // A child may register many interfaces. Merge new parent groups
    // in first-seen order, preserving the special first position.
    auto add = [this](SfxGroupId group) {
        if (group == SfxGroupId::NONE
            || std::find(_vGroups.begin(), _vGroups.end(), group) != _vGroups.end())
            return;
        if (group == SfxGroupId::Intern)
            _vGroups.insert(_vGroups.begin(), group);
        else
            _vGroups.push_back(group);
    };
    if (_pParentPool)
        for (auto group : _pParentPool->_vGroups)
            add(group);
    for (size_t i = 0; i < rInterface.Count(); ++i)
        add(rInterface.pSlots[i].GetGroupId());""")
    signature = 'OUString SfxSlotPool::SeekGroup('
    old = body(text, signature)
    # Keep resource lookup and error handling. SeekSlot locates inherited
    # groups by ID only when their commands are actually enumerated.
    text = replace(text, signature, 'ae3f68289319fb165c0b2a13a02ee94139d955fef7d36d95dfca8d7a2f73dfb2',
                   old[:old.index('        if ( _pParentPool )')] + old[old.index('        TranslateId'):])
    text = replace(text, 'const SfxSlot* SfxSlotPool::SeekSlot(', 'b671be4fc6aea424a4f4a3a40ba7f595991f688cab2ee9d3b93443390dd83fa1', """
    // Zero denotes the parent iterator. Positive indices denote this
    // pool's local interfaces. Each ancestor maintains its own cursor.
    _nCurInterface = nStartInterface;
    _nCurMsg = 0;
    if (_nCurGroup >= _vGroups.size())
        return nullptr;
    if (!_nCurInterface)
    {
        if (_pParentPool)
        {
            auto& groups = _pParentPool->_vGroups;
            auto it = std::find(groups.begin(), groups.end(), _vGroups[_nCurGroup]);
            if (it != groups.end())
            {
                _pParentPool->_nCurGroup = static_cast<sal_uInt16>(it - groups.begin());
                if (auto slot = _pParentPool->FirstSlot())
                    return slot;
            }
        }
        _nCurInterface = 1;
    }
    return NextSlot();""")
    return replace(text, 'const SfxSlot* SfxSlotPool::NextSlot(', '1b9dbe081b224221c46fd81762cc149d73e7370d358b36a7ac20429f813b2d66', """
    if (_nCurGroup >= _vGroups.size())
        return nullptr;
    if (!_nCurInterface)
    {
        if (_pParentPool)
            if (auto slot = _pParentPool->NextSlot())
                return slot;
        _nCurInterface = 1;
        _nCurMsg = 0;
    }
    const auto group = _vGroups[_nCurGroup];
    while (_nCurInterface <= _vInterfaces.size())
    {
        const auto* iface = _vInterfaces[_nCurInterface - 1];
        while (_nCurMsg < iface->Count())
        {
            const auto& slot = iface->pSlots[_nCurMsg++];
            if (slot.GetGroupId() == group)
                return &slot;
        }
        if (_nCurInterface == _vInterfaces.size())
            break;
        ++_nCurInterface;
        _nCurMsg = 0;
    }
    return nullptr;""")


def commands(text):
    return replace(text, 'const SfxSlot* SfxInterface::GetSlot( const OUString&', '16df7b2a92a75a0e9f5dddad16e0ca649cb5f672469726fcd84f1898611cbedb', """
    std::u16string_view command = rCommand;
    for (auto iface = this; iface; iface = iface->pGenoType)
    {
        // Upstream strips one literal prefix per inheritance level.
        if (command.starts_with(u".uno:"))
            command.remove_prefix(5);
        for (sal_uInt16 i = 0; i < iface->nCount; ++i)
            if (iface->pSlots[i].GetUnoName().equalsIgnoreAsciiCase(command))
                return iface->pSlots + i;
    }
    return nullptr;""")


def properties(text):
    return replace(text, 'SfxItemPropertyMap::getByName(', '0dd54075ea066c530d9a76cb59dddd07091b95ba77e8d804ebc0413e57ad0fa5', """
    // The sorted vector contains unique names. Return on equality and
    // skip the common prefix already established at both boundaries.
    size_t lo = 0, hi = m_aMap.size(), left = 0, right = 0;
    while (lo < hi)
    {
        const size_t mid = lo + (hi - lo) / 2;
        const auto* entry = m_aMap[mid];
        const std::u16string_view key = entry->aName;
        size_t n = left < right ? left : right;
        while (n < key.size() && n < rName.size() && key[n] == rName[n])
            ++n;
        if (n == key.size() && n == rName.size())
            return entry;
        if (n == key.size() || (n < rName.size() && key[n] < rName[n]))
        {
            left = n;
            lo = mid + 1;
        }
        else
        {
            right = n;
            hi = mid;
        }
    }
    return nullptr;""")


def items(text):
    signature = 'SfxItemState SfxItemSet::GetItemState_ForWhichID('
    # Resolve explicit items first. Only a complete miss needs to
    # distinguish UNKNOWN from DEFAULT. Preserve tracker order even when
    # the map is empty and do not follow a disabled or invalid item.
    text = replace(text, signature, 'a753c2ae838d619f7863e0554fd5153f508247b364f9fc44e958a25fd8813808', """
    for (const SfxItemSet* set = this; set; set = set->GetParent())
    {
        if (set->m_pAccessTracker && !set->m_bAccessTrackerIgnore)
        {
            auto& ids = *set->m_pAccessTracker;
            if (std::find(ids.begin(), ids.end(), nWhich) == ids.end())
                ids.push_back(nWhich);
        }

        const auto& items = set->m_aPoolItemMap;
        // Avoid a hash bucket division on SPARC V7 for tiny maps.
        if (items.size() <= 4)
        {
            for (auto it = items.begin(); it != items.end(); ++it)
                if (it->first == nWhich)
                    return GetItemState_ForIter(it, ppItem);
        }
        else
        {
            auto it = items.find(nWhich);
            if (it != items.end())
                return GetItemState_ForIter(it, ppItem);
        }
        if (eState != SfxItemState::UNKNOWN && eState != SfxItemState::DEFAULT)
        {
            if (!set->GetRanges().doesContainWhich(nWhich))
                return eState;
            eState = SfxItemState::DEFAULT;
        }
        if (!bSrchInParent)
            break;
    }
    if (eState == SfxItemState::UNKNOWN)
    {
        for (const SfxItemSet* set = this; set; set = set->GetParent())
        {
            if (set->GetRanges().doesContainWhich(nWhich))
                return SfxItemState::DEFAULT;
            if (!bSrchInParent)
                break;
        }
    }
    return eState;""")
    # Both cross-pool clone loops only transfer explicitly SET items.
    probe = 'SfxItemState::SET == GetItemState_ForWhichID(SfxItemState::UNKNOWN, nWhich, false, &pItem )'
    if text.count(probe) != 2:
        raise ValueError('review cross-pool clone lookups')
    text = text.replace(probe, probe.replace('::UNKNOWN', '::DEFAULT'))
    # Equality compares an explicit iterator entry to the other set.
    # Both missing states differ from SET, INVALID and DISABLED.
    compare = 'aStateB(rCmp.GetItemState_ForWhichID(SfxItemState::UNKNOWN, nWhich, false, &pItem2))'
    if text.count(compare) != 1:
        raise ValueError('review explicit item comparison')
    text = text.replace(compare, compare.replace('::UNKNOWN', '::DEFAULT'))
    signature = 'bool SfxItemSet::HasItem('
    old = body(text, signature)
    text = replace(text, signature, '815df395fb37e3bd22d2daf48b8e66282113f67fe7fc4a2ed651cde8a2ed5ca7',
                   '    // The helper records access. Only SET matters to this caller.\n'
                   + old[old.index('    const bool bRet'):].replace(
                       'SfxItemState::UNKNOWN', 'SfxItemState::DEFAULT'))
    signature = 'bool SfxItemSet::Set\n('
    old = body(text, signature)
    return replace(text, signature, '87b923e2b4d21c1be14e629d838e8c6cf513782ac7516f8c3e49babdc25f4cf8', old[:old.index('    bool bRet = false;')] + """
    // A tracked source must still observe every intersecting ID, even
    // when no explicit value can be copied from the whole chain.
    for (auto set = &rSet; ; set = set->GetParent())
    {
        if (!set)
            return false;
        if (!set->m_aPoolItemMap.empty()
            || (set->m_pAccessTracker && !set->m_bAccessTrackerIgnore))
            break;
    }
    const auto& dest = GetRanges();
    const auto& source = rSet.GetRanges();
    bool changed = false;
    sal_Int32 i = 0, j = 0;
    while (i < dest.size() && j < source.size())
    {
        const auto a = dest[i], b = source[j];
        const unsigned last = std::min(a.second, b.second);
        bool sparse = true;
        for (unsigned id = std::max(a.first, b.first); id <= last; ++id)
        {
            // On a wide interval, skip absent IDs only if the entire
            // chain is sparse and untracked. Recheck after each Put:
            // a change callback may have added an item or a tracker.
            if (sparse && last - id >= 32)
            {
                unsigned next = last + 1, budget = 8;
                for (auto set = &rSet; set && next != id; set = set->GetParent())
                {
                    const auto& items = set->m_aPoolItemMap;
                    if (items.size() > budget
                        || (set->m_pAccessTracker && !set->m_bAccessTrackerIgnore))
                    {
                        sparse = false;
                        next = id;
                        break;
                    }
                    budget -= items.size();
                    for (const auto& entry : items)
                        if (entry.first >= id && entry.first < next)
                            next = entry.first;
                }
                if (next > last)
                    break;
                id = next;
            }
            const SfxPoolItem* item;
            if (rSet.HasItem(static_cast<sal_uInt16>(id), &item))
                changed |= nullptr != Put(*item);
        }
        if (a.second <= b.second)
            ++i;
        if (b.second <= a.second)
            ++j;
    }
    return changed;""")


units = {'sfx2/source/control/msgpool': groups, 'sfx2/source/control/objface': commands,
         'svl/source/items/itemprop': properties, 'svl/source/items/itemset': items}


def apply(src, out):
    for stem, transform in units.items():
        path = Path(stem + '.cxx')
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('x') as stream:
            stream.write(transform((src / path).read_text()))
