# SPDX-License-Identifier: MPL-2.0
"""Reuse property positions in Writer and Calc, retaining no document values."""
from hashlib import sha256
from pathlib import Path

directory = 'sw/source/core/unocore/'
cells = 'sc/source/ui/unoobj/cellsuno'
sources = {
    'cellsuno': '27cd2ee0f4c383d30d3759a293721a0b24dca9b70d866d12bcb2d5558a7dd091',
    'unoobj': 'f251b0b75d89c0c8bfe8631f2a206086c8cc1e6772cce4ae823eba0a5f04212d',
    'unoport': 'b69dc5a51a2c7ef5636db4e74ab12cc730a6cea0cb6d53f57b16572367deec17',
    'unoparagraph': 'f8016a47891ce0a829a1683bcccfe1fe236120018590298d15f53ba9930efa76',
}
controls = {
    cells: 'b701e003081ddcb972a7f072070e287a7cd8e8ecf0b5dcfdddcd80c29480a947',
    directory+'unoobj': 'c374426b7732c20965fe3aeba19a2270fa9f84a63223ad73d7d9b46ea530e84a',
    directory+'unoport': 'cf49e642ccb4781ffef98c138902089766057d32913a531d780b004f73c6af70',
    directory+'unoparagraph': '099c5727cde546af1946cbcfa6f17655d81e2ce5612802bb391ae50b97d95862',
}
split = {directory+'unoobj', directory+'unoparagraph', cells}

# Each guarded reader remembers only small integer positions. Even on a
# reentrant export the candidate must match the current map and exact name.
plan = """
namespace {
struct PropertyPlan251
{
    sal_uInt16 slots[512]{};

    const SfxItemPropertyMapEntry* resolve(const SfxItemPropertyMap& map,
                                           size_t index, const OUString& name)
    {
        const auto& entries = map.getPropertyEntries();
        if (index >= 512 || entries.size() > 65535)
            return map.getByName(name);
        auto& slot = slots[index];
        if (slot < entries.size() && entries[slot]->aName == name)
            return entries[slot];
        auto it = std::lower_bound(entries.begin(), entries.end(), name,
            [](const auto* entry, const OUString& key) { return entry->aName < key; });
        if (it == entries.end() || (*it)->aName != name)
            return nullptr;
        slot = static_cast<sal_uInt16>(it - entries.begin());
        return *it;
    }
};
}
"""

signature = """uno::Sequence< beans::PropertyState >
getResolvedStates251(
            SwPaM& rPaM, const SfxItemPropertySet& rPropSet,
            const uno::Sequence< OUString >& rPropertyNames,
            const SwGetPropertyStatesCaller eCaller,
            const SfxItemPropertyMapEntry* const* entries)"""


def change(text, old, new):
    if text.count(old) != 1:
        raise ValueError(('review property path', old))
    return text.replace(old, new)


# UNO sequences construct every Any and OUString, even for entries that
# are discarded by direct-only queries. Grow only on emitted values.
capacity = """
namespace {
template<typename Sequence, typename Item>
auto& outputSlot251(Sequence& values, Item*& data, sal_Int32 used, sal_Int32 limit)
{
    if (used == values.getLength())
    {
        // At most limit entries are ever emitted. Avoid signed overflow.
        const sal_Int32 step = used ? used : 4;
        values.realloc(used + std::min(step, sal_Int32(limit - used)));
        data = values.getArray();
    }
    return data[used];
}
}
"""


def direct_cells(body):
    first = body.index('    uno::Sequence < beans::GetDirectPropertyTolerantResult >')
    last = body.index('    const SfxItemPropertyMap&',first)
    body = body[:first] + '''    uno::Sequence<beans::GetDirectPropertyTolerantResult> aReturns;
    beans::GetDirectPropertyTolerantResult* output = nullptr;

''' + body[last:]
    # An unknown property is excluded from the compact direct-only result.
    # Do not touch getPropertyValuesTolerant's per-input error slots.
    first = body.index('        if (!pEntry)')
    last = body.index('            sal_uInt16 nItemWhich',first)
    body = body[:first] + '        if (pEntry)\n        {\n' + body[last:]
    body = change(body,'pReturns[j].State = GetOnePropertyState','const auto state = GetOnePropertyState')
    body = change(body,'if (pReturns[j].State == beans::PropertyState_DIRECT_VALUE)\n            {',
                  '''if (state == beans::PropertyState_DIRECT_VALUE)
            {
                auto& result = outputSlot251(aReturns, output, j, nCount);
                result.State = state;''')
    return body.replace('pReturns[j].','result.').replace('if (j < nCount)','if (j < aReturns.getLength())')


def transform(stem, text):
    unit = Path(stem).name
    if sha256(text.encode()).hexdigest() != sources[unit]:
        raise ValueError(('review property source', stem))
    if stem == cells:
        # Preserve derived-class maps, partial/unknown results, item aliases
        # and the output order. The same range can be edited between reads.
        first = text.index('uno::Sequence<beans::PropertyState> SAL_CALL ScCellRangesBase::getPropertyStates(')
        text = text[:first] + plan + capacity + text[first:]
        for method in ('getPropertyStates', 'getPropertyValues', 'getPropertyValuesTolerant',
                       'getDirectPropertyValuesTolerant'):
            start = text.index('ScCellRangesBase::'+method+'(')
            end = text.index('\n}',start)
            body = change(text[start:end], 'SolarMutexGuard aGuard;',
                          'SolarMutexGuard aGuard;\n    static PropertyPlan251 plan;')
            if method == 'getPropertyStates':
                body = change(body, '[this, &rPropertyMap](const auto& rName) ->',
                              '[this, &rPropertyMap, ordinal = size_t(0)](const auto& rName) mutable ->')
                body = change(body, 'rPropertyMap.getByName( rName )',
                              'plan.resolve(rPropertyMap, ordinal++, rName)')
            else:
                body = change(body, 'rPropertyMap.getByName( aPropertyNames[i] )',
                              'plan.resolve(rPropertyMap, i, aPropertyNames[i])')
            if method == 'getDirectPropertyValuesTolerant':
                body = direct_cells(body)
            text = text[:start]+body+text[end:]
        return text
    if unit == 'unoobj':
        old = text.index('uno::Sequence< beans::PropertyState >\nSwUnoCursorHelper::GetPropertyStates(')
        brace = text.index('\n{', old)
        end = text.index('\n}', brace)+2
        body = change(text[brace:end], 'rMap.getByName( pNames[i] )',
                      'entries ? entries[i] : rMap.getByName( pNames[i] )')
        return (text[:old] + signature + body + '\n\n' + text[old:brace] + """
{
    return getResolvedStates251(rPaM, rPropSet, rPropertyNames, eCaller, nullptr);
}""" + text[end:])

    if unit == 'unoport':
        start = text.index('uno::Sequence< beans::GetDirectPropertyTolerantResult > SwXTextPortion::GetPropertyValuesTolerant_Impl(')
        head, tail = text[:start], text[start:]
        tail = change(tail, '        uno::Sequence< beans::PropertyState > aPropertyStates;', """
        // SolarMutexGuard protects the plan. Entry pointers are local to this
        // request. List autoformat retains its own property-state handling.
        static PropertyPlan251 plan;
        const SfxItemPropertyMapEntry* local[256];
        std::unique_ptr<const SfxItemPropertyMapEntry*[]> large;
        if (nProps > 256)
            large.reset(new const SfxItemPropertyMapEntry*[nProps]);
        auto entries = large ? large.get() : local;
        for (sal_Int32 i = 0; i < nProps; ++i)
            entries[i] = plan.resolve(rPropMap, i, pProp[i]);
        uno::Sequence< beans::PropertyState > aPropertyStates;""")
        tail = change(tail, """SwUnoCursorHelper::GetPropertyStates(
                    rUnoCursor, *m_pPropSet,
                    rPropertyNames,
                    SW_PROPERTY_STATE_CALLER_SWX_TEXT_PORTION_TOLERANT );""",
                      """getResolvedStates251(rUnoCursor, *m_pPropSet, rPropertyNames,
                    SW_PROPERTY_STATE_CALLER_SWX_TEXT_PORTION_TOLERANT, entries);""")
        tail = change(tail, 'rPropMap.getByName( pProp[i] )', 'entries[i]')
        tail = change(tail, '                aResult.Name = pProp[i];\n', '')
        tail = change(tail, '                        aResultVector.push_back( aResult );',
                      '''                        aResult.Name = pProp[i];
                        aResultVector.push_back(std::move(aResult));''')
        # Most text properties are inherited. Preserve the Ruby override
        # and run all original error handlers for candidates that need a value.
        tail = change(tail,'            beans::GetDirectPropertyTolerantResult aResult;',
                      """            if (bDirectValuesOnly && pPropertyStates[i] != beans::PropertyState_DIRECT_VALUE
                && m_ePortionType != PORTION_RUBY_START
                && (entries[i] || pPropertyStates[i] == beans::PropertyState::PropertyState_MAKE_FIXED_SIZE))
                continue;
            beans::GetDirectPropertyTolerantResult aResult;""")
        return head + plan + signature + ';\n\n' + tail

    start = text.index('uno::Sequence< beans::GetDirectPropertyTolerantResult >\nSwXParagraph::GetPropertyValuesTolerant_Impl(')
    end = text.index('\nbool ::sw::GetDefaultTextContentValue', start)
    body = change(text[start:end], '    for (const OUString& rProp : rPropertyNames)',
                  '''    static PropertyPlan251 plan; // protected by SolarMutexGuard above
    size_t ordinal = 0;
    for (const OUString& rProp : rPropertyNames)''')
    body = change(body, 'rPropMap.getByName( rProp )', 'plan.resolve(rPropMap, ordinal++, rProp)')
    body = change(body, '            rResult.Name = rProp;\n', '')
    body = change(body, '                    rResult.Value  = std::move(aValue);',
                  '''                    rResult.Name = rProp;
                    rResult.Value  = std::move(aValue);''')
    body = change(body,'aResult( nProps );','aResult( bDirectValuesOnly ? 0 : nProps );')
    body = change(body,'*pResult = aResult.getArray();','*pResult = bDirectValuesOnly ? nullptr : aResult.getArray();')
    body = change(body,'&rResult = pResult[nIdx];','&rResult = outputSlot251(aResult, pResult, nIdx, nProps);')
    body = change(body,'    aResult.realloc( nIdx );','    if (nIdx < aResult.getLength())\n        aResult.realloc( nIdx );')
    text = text[:start] + plan + capacity + body + text[end:]
    # Register a document position only for states which actually inspect it.
    cursor = '    SwPosition aPos(rTextNode);\n    SwPaM aPam(aPos);\n'
    text = change(text, cursor, '')
    for case in ('FN_UNO_NUM_RULES', 'FN_UNO_PARA_CONDITIONAL_STYLE_NAME', 'FN_UNO_PAGE_STYLE'):
        anchor = '        case '+case+':\n        {\n'
        text = change(text, anchor, anchor+'            SwPosition aPos(rTextNode);\n            SwPaM aPam(aPos);\n')
    return text
