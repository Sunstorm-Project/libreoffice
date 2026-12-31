# SPDX-License-Identifier: MPL-2.0
"""Reuse property positions in Writer and Calc, retaining no document values."""
from hashlib import sha256
from pathlib import Path
import re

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


# Tolerant setters emit failures in input order. Successful assignments
# must not construct a result slot or retain the corresponding name.
def sparse_failures(text, calc):
    start = text.index('::setPropertyValuesTolerant(')
    end = text.index('\n}', start)
    body = text[start:end]
    if calc:
        body = change(body,'        std::unique_ptr<const SfxItemPropertyMapEntry*[]> pMapArray(new const SfxItemPropertyMapEntry*[nCount]);',
                      '''        static PropertyPlan251 plan;
        const SfxItemPropertyMapEntry* local[64];
        std::unique_ptr<const SfxItemPropertyMapEntry*[]> large;
        if (nCount > 64)
            large.reset(new const SfxItemPropertyMapEntry*[nCount]);
        auto pMapArray = large ? large.get() : local;''')
        body = change(body,'rPropertyMap.getByName( pNames[i] )',
                      'plan.resolve(rPropertyMap, i, pNames[i])')
        first = body.index('        uno::Sequence < beans::SetPropertyTolerantFailed >')
        last = body.index('        const SfxItemPropertyMap&',first)
        body = body[:first]+body[last:]
        marker = '        sal_Int32 nFailed(0);'
        indent,limit,names = '        ','nCount','pNames'
        body = change(body,'        aReturns.realloc(nFailed);\n\n        return aReturns;',
                      '        return failures.finish();')
    else:
        first = body.index('    sal_Int32 nFailed = 0;')
        last = body.index('\n\n',first)
        marker = body[first:last]
        indent,limit,names = '    ','nProps','pProp'
        body = change(body,'rPropMap.getByName( pProp[i] )','setterPlan.resolve(rPropMap, i, pProp[i])')
        body = change(body,'    aFailed.realloc( nFailed );\n    return aFailed;',
                      '    return failures.finish();')
    body = change(body,marker,indent+'PropertyFailures251 failures('+limit+');')
    if not calc:
        body = change(body,'    PropertyFailures251 failures(nProps);',
                      '    static PropertyPlan251 setterPlan;\n    PropertyFailures251 failures(nProps);')
    body,n = re.subn(r'(?m)^ +p(?:Failed|Returns)\[\s*nFailed\s*\]\.Name\s*= '+names+r'\[i\];\n','',body)
    if n!=(3 if calc else 1):
        raise ValueError('review failure names')
    body,n = re.subn(r'p(?:Failed|Returns)\[\s*nFailed\+\+\s*\]\.Result\s*=\s*'
                     r'(beans::TolerantPropertySetResultType::[A-Z_]+);',
                     r'failures.add('+names+r'[i], \1);',body)
    if n!=(4 if calc else 6) or 'nFailed' in body:
        raise ValueError('review failure results')
    return text[:start]+body+text[end:]


failures = """
namespace {
class PropertyFailures251
{
    uno::Sequence<beans::SetPropertyTolerantFailed> values;
    beans::SetPropertyTolerantFailed* data = nullptr;
    sal_Int32 used = 0;
    const sal_Int32 limit;
public:
    explicit PropertyFailures251(sal_Int32 count) : limit(count) {}
    void add(const OUString& name, sal_Int16 code)
    {
        auto& item = outputSlot251(values, data, used, limit);
        item.Name = name;
        item.Result = code;
        ++used;
    }
    uno::Sequence<beans::SetPropertyTolerantFailed> finish()
    {
        if (used < values.getLength())
            values.realloc(used);
        return std::move(values);
    }
};
}
"""

# Call only from the validated, one-at-a-time tolerant setter loops.
# Keep the Any snapshot across node updates. Batch writes still apply
# properties with side effects first and group all remaining attributes.
single = """void setResolvedProperty251(SwPaM& rPaM,
    const SfxItemPropertyMapEntry* pEntry, uno::Any rValue)"""


def resolved_setter(text):
    first = text.index('    for (const auto& [pEntry, rValue] : aSideEffectsEntries)')
    brace = text.index('\n    {',first)
    end = text.index('\n    }',brace)+6
    body = text[brace:end]
    if body.count('SwUnoCursorHelper::SetCursorAttr(')!=1:
        raise ValueError('review single attribute setter')
    # Share the original one-item path rather than duplicating it.
    body = body.replace('\n    ', '\n')
    body = change(body, '    SfxItemSet aItemSet(rDoc.GetAttrPool(), pEntry->nWID, pEntry->nWID);',
                  '''    const auto id = pEntry->nWID;
    SfxItemSet aItemSet = dedicated
        ? SfxItemSet(rDoc.GetAttrPool(), id, id)
        : SfxItemSet(rDoc.GetAttrPool(), WhichRangesContainer().MergeRange(id, id));''')
    helper = single + ';\n\n' + """static void applyProperty251(SwPaM& rPaM, SwDoc& rDoc,
    const SfxItemPropertyMapEntry* pEntry, const uno::Any& rValue,
    SetAttrMode nAttrMode, bool dedicated)""" + body + '\n\n' + single + """
{
    applyProperty251(rPaM, rPaM.GetDoc(), pEntry, rValue, SetAttrMode::DEFAULT,
                     propertyCausesSideEffectsInNodes(pEntry->nWID));
}

"""
    text = text[:brace]+'\n        applyProperty251(rPaM, rDoc, pEntry, rValue, nAttrMode, true);'+text[end:]
    first = text.index('void SwUnoCursorHelper::SetPropertyValues(',text.index('static bool propertyCausesSideEffectsInNodes('))
    return text[:first]+helper+text[first:]


def transform(stem, text):
    unit = Path(stem).name
    if sha256(text.encode()).hexdigest() != sources[unit]:
        raise ValueError(('review property source', stem))
    if stem == cells:
        # Preserve derived-class maps, partial/unknown results, item aliases
        # and the output order. The same range can be edited between reads.
        first = text.index('uno::Sequence<beans::PropertyState> SAL_CALL ScCellRangesBase::getPropertyStates(')
        text = text[:first] + plan + capacity + failures + text[first:]
        text = sparse_failures(text,True)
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
        text = resolved_setter(text)
        old = text.index('uno::Sequence< beans::PropertyState >\nSwUnoCursorHelper::GetPropertyStates(')
        brace = text.index('\n{', old)
        end = text.index('\n}', brace)+2
        body = change(text[brace:end], 'rMap.getByName( pNames[i] )',
                      'entries ? entries[i] : rMap.getByName( pNames[i] )')
        return (text[:old] + signature + body + '\n\n' + text[old:brace] + """
{
    return getResolvedStates251(rPaM, rPropSet, rPropertyNames, eCaller, nullptr);
}""" + text[end:])

    text = sparse_failures(text,False)
    at = text.rindex('uno::Sequence< beans::SetPropertyTolerantFailed >',0,
                     text.index('::setPropertyValuesTolerant('))
    text = text[:at]+plan+capacity+failures+single+';\n\n'+text[at:]
    if unit == 'unoport':
        text = change(text,'''SwUnoCursorHelper::SetPropertyValue(
                                rUnoCursor, *m_pPropSet, pProp[i], pValue[i] );''',
                      'setResolvedProperty251(rUnoCursor, pEntry, pValue[i]);')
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
        tail = change(tail,'    std::vector< beans::GetDirectPropertyTolerantResult > aResultVector;',
                      '''    uno::Sequence<beans::GetDirectPropertyTolerantResult> results;
    beans::GetDirectPropertyTolerantResult* output = nullptr;
    sal_Int32 used = 0;''')
        tail = change(tail,'''                std::vector<beans::PropertyState> aStates;
                for (const auto& rPropertyName : rPropertyNames)
                {
                    aStates.push_back(m_pPropSet->getPropertyState(rPropertyName, *pListSet));
                }
                aPropertyStates = comphelper::containerToSequence(aStates);''',
                      '''                aPropertyStates.realloc(nProps);
                auto states = aPropertyStates.getArray();
                for (sal_Int32 i = 0; i < nProps; ++i)
                    states[i] = m_pPropSet->getPropertyState(pProp[i], *pListSet);''')
        tail = change(tail, '                        aResultVector.push_back( aResult );',
                      '''                        aResult.Name = pProp[i];
                        outputSlot251(results, output, used, nProps) = std::move(aResult);
                        ++used;''')
        tail = change(tail,'    return comphelper::containerToSequence(aResultVector);',
                      '''    if (used < results.getLength())
        results.realloc(used);
    return results;''')
        # Most text properties are inherited. Preserve the Ruby override
        # and run all original error handlers for candidates that need a value.
        tail = change(tail,'            beans::GetDirectPropertyTolerantResult aResult;',
                      """            if (bDirectValuesOnly && pPropertyStates[i] != beans::PropertyState_DIRECT_VALUE
                && m_ePortionType != PORTION_RUBY_START
                && (entries[i] || pPropertyStates[i] == beans::PropertyState::PropertyState_MAKE_FIXED_SIZE))
                continue;
            beans::GetDirectPropertyTolerantResult aResult;""")
        return head + signature + ';\n\n' + tail

    text = change(text,'''SwUnoCursorHelper::SetPropertyValue(
                        aCursor, m_rPropSet, pProp[i], pValue[i]);''',
                  'setResolvedProperty251(aCursor, pEntry, pValue[i]);')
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
    text = text[:start] + body + text[end:]
    # Register a document position only for states which actually inspect it.
    cursor = '    SwPosition aPos(rTextNode);\n    SwPaM aPam(aPos);\n'
    text = change(text, cursor, '')
    for case in ('FN_UNO_NUM_RULES', 'FN_UNO_PARA_CONDITIONAL_STYLE_NAME', 'FN_UNO_PAGE_STYLE'):
        anchor = '        case '+case+':\n        {\n'
        text = change(text, anchor, anchor+'            SwPosition aPos(rTextNode);\n            SwPaM aPam(aPos);\n')
    return text
