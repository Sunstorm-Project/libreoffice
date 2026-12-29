# SPDX-License-Identifier: MPL-2.0
"""Index the two media argument lists without changing conversion or precedence."""
from pathlib import Path
import re
import sys

units = (Path('sfx2/source/appl/appuno.cxx'),)


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review media conversion at '+old[:80])
    return text.replace(old, new)


def index(formal, special):
    names = sorted(set(formal + special), key=lambda k: (len(k), k))
    if len(formal) != 29 or len(special) != 62 or len(names) != 88:
        raise ValueError('review formal and additional media names')
    rows, offsets = [], []
    for length in range(len(names[-1])+2):
        offsets.append(len(rows))
        for key in names:
            if len(key) == length:
                i = formal.index(key)+1 if key in formal else 0
                j = special.index(key)+1 if key in special else 0
                rows.append(f'        {{{len("".join(names[:len(rows)]))}, {i}, {j}}},')
    return '''namespace {
struct MediaName251 { sal_uInt16 offset; sal_uInt8 formal, additional; };
static MediaName251 mediaName251(OUString const& name)
{
    // Each length has a small range. Check every code unit before using
    // either index. The same name can have both kinds of argument.
    static constexpr char text[] =
''' + ''.join(f'        "{key}"\n' for key in names) + '''        ;
    static constexpr sal_uInt8 start[] = {''' + ', '.join(map(str, offsets)) + '''};
    static constexpr MediaName251 rows[] = {
''' + '\n'.join(rows) + '''
    };
    auto length = name.getLength();
    if (length > static_cast<sal_Int32>(std::size(start) - 2))
        return {};
    for (unsigned i = start[length]; i < start[length+1]; ++i)
    {
        auto p = text + rows[i].offset;
        sal_Int32 j = 0;
        while (j < length && name[j] == p[j])
            ++j;
        if (j == length)
            return rows[i];
    }
    return {};
}
}
'''


def conversions(actions):
    # Share only byte-identical branches after factoring out the slot and
    # diagnostic. In particular, keep inverted booleans and empty-string
    # exceptions separate. The two item constructors both take sal_uInt16.
    helpers = []
    for kind, count in [('Bool', 19), ('String', 13)]:
        pattern = (r'            \{\n' + (
            r'                bool bVal = false;\n'
            r'                bool bOK = \(rProp.Value >>= bVal\);\n' if kind == 'Bool' else
            r'                OUString sVal;\n'
            r'                bool bOK = \(\(rProp.Value >>= sVal\) && !sVal.isEmpty\(\)\);\n')
            + r'                DBG_ASSERT\( bOK, ("[^"\n]+") \);\n'
              r'                if \(bOK\)\n'
              r'                    rSet.Put\( Sfx'+kind+r'Item\( (SID_\w+), '
            + ('bVal' if kind == 'Bool' else 'sVal') + r' \) \);\n            \}\n')
        bodies = set()
        for i, action in enumerate(actions):
            match = re.fullmatch(pattern, action)
            if match:
                reason, slot = match.groups()
                bodies.add(once(once(action, slot, 'slot'), reason, 'reason'))
                actions[i] = f'                    put{kind}251({slot}, {reason});\n'
        if len(bodies) != 1 or sum(f'put{kind}251(' in a for a in actions) != count:
            raise ValueError('review shared media conversion '+kind)
        helpers.append(f'            auto put{kind}251 = [&](sal_uInt16 slot, [[maybe_unused]] const char* reason)\n'
                       + bodies.pop().rstrip() + ';\n')
    return ''.join(helpers)


def input_fields(text):
    table = text.split('constexpr SfxFormalArgument aFormalArgs[] = {')[1].split('};')[0]
    formal = []
    factories = {}
    for line in table.splitlines():
        if not line.strip() or line.startswith('//'):
            continue
        # Only skip absent simple arguments with the known built-in factories.
        row = re.fullmatch(r' +\{ static_cast<const SfxType\*>\(&aSfx(?:String|Bool|Int16)Item_Impl\), u"(\w+)"_ustr, \w+ *\},', line)
        if not row:
            raise ValueError('review media factory '+line)
        factory = line.split('(&')[1].split(')')[0]
        factories.setdefault(factory, []).append(len(formal))
        formal.append(row[1])
    constants = dict(re.findall(r'constexpr OUString (\w+) = u"([A-Za-z0-9]+)"_ustr;', text))
    start = text.index('            const OUString& aName = rProp.Name;', text.index('else if ( bIsMediaDescriptor )'))
    end = text.index('#ifdef DBG_UTIL\n            else\n                --nFoundArgs;\n#endif', start)
    body = text[start:end].split('\n', 1)[1]
    parts = re.split(r'^            (?:else )?if *\( *aName == (\w+|"[A-Za-z]+") *\)\n', body, flags=re.M)
    if parts[0] or 'aName' in ''.join(parts[2::2]) or re.search(r'\b(?:break|continue|goto)\b', body):
        raise ValueError('review media branches')
    special = [key.strip('"') if key.startswith('"') else constants[key] for key in parts[1::2]]
    return formal, special, factories, start, end, parts[2::2]


def incoming(text):
    formal, special, factories, start, end, actions = input_fields(text)
    cases = []
    helpers = conversions(actions)
    for number, (name, action) in enumerate(zip(special, actions, strict=True), 1):
        cases.append(f'                case {number}: // {name}\n'+action+'                    break;\n')
    text = once(text, text[start:end]+'''#ifdef DBG_UTIL
            else
                --nFoundArgs;
#endif''', helpers + '''            switch (additional251[at251++])
            {
'''+''.join(cases)+'''                default:
#ifdef DBG_UTIL
                    --nFoundArgs;
#endif
                    break;
            }''')
    marker = 'static bool isMediaDescriptor('
    text = once(text, marker, index(formal, special)+'\n'+marker)
    marker = '    else if ( bIsMediaDescriptor )\n    {\n        for ( const beans::PropertyValue& rProp : rArgs )'
    text = once(text, marker, marker.replace('        for (', '        sal_Int32 at251 = 0;\n        for ('))
    marker = '    for ( sal_uInt16 nArgs=0; nArgs<nMaxArgs; nArgs++ )'
    # Each factory has one shared SfxType. Include every compound
    # position, even if only a qualified sub-property was supplied.
    compound = ''.join(f'        if (aFormalArgs[{indices[0]}].pType->nAttribs)\n'
                       f'            pending251 |= {sum(1<<i for i in indices):#x}u;\n'
                       for indices in factories.values())
    text = once(text, marker, '''    static_assert(nMediaArgsCount <= 32);
    unsigned pending251 = 0;
    bool hasAdditional251 = false;
    beans::PropertyValue const* formal251[nMediaArgsCount];
    sal_uInt8 local251[32];
    std::unique_ptr<sal_uInt8[]> extra251;
    sal_uInt8* additional251 = local251;
    if (bIsMediaDescriptor)
    {
        if (rArgs.getLength() > 32)
        {
            extra251.reset(new sal_uInt8[rArgs.getLength()]);
            additional251 = extra251.get();
        }
        sal_Int32 pos251 = 0;
        for (auto const& prop : rArgs)
        {
            const auto key = mediaName251(prop.Name);
            additional251[pos251++] = key.additional;
            hasAdditional251 |= key.additional != 0;
            if (key.formal)
            {
                const auto n = key.formal - 1;
                const unsigned bit = 1u << n;
                if (!(pending251 & bit))
                    formal251[n] = &prop;
                pending251 |= bit;
            }
        }
'''+compound+'''    }
'''+marker)
    marker = '        const SfxFormalArgument &rArg = bIsMediaDescriptor ? aFormalArgs[nArgs] : pSlot->GetFormalArgument( nArgs );'
    text = once(text, marker, '''        if (bIsMediaDescriptor)
        {
            // Visit present arguments in formal order. Simple positions
            // are marked only after storing their first matching property.
            if (!pending251)
                break;
            while (!(pending251 & 1u))
            {
                ++nArgs;
                pending251 >>= 1;
            }
            pending251 >>= 1;
        }
'''+marker)
    marker = '        sal_Int32 at251 = 0;'
    text = once(text, marker, '''#ifndef DBG_UTIL
        if (!hasAdditional251)
            return;
#else
        (void)hasAdditional251;
#endif
'''+marker)
    return once(text, '''            auto pProp = std::find_if(rArgs.begin(), rArgs.end(),
                [&rArg](const beans::PropertyValue& rProp) { return rProp.Name == rArg.aName; });
            if (pProp != rArgs.end())''', '''            auto pProp = bIsMediaDescriptor ? formal251[nArgs]
                : std::find_if(rArgs.begin(), rArgs.end(),
                    [&rArg](const beans::PropertyValue& rProp) { return rProp.Name == rArg.aName; });
            if (pProp && pProp != rArgs.end())''')


def count(text):
    # Only the empty/non-empty result is used outside DBG_UTIL. Keep
    # parent searches and the distinct HasItem call in their original order.
    if text.count('nProps') != 7:
        raise ValueError('review property count use')
    start = text.index('            sal_Int32 nAdditional=0;')
    end = text.index('            // consider additional arguments', start)
    checks = text[start:end].split(';\n', 1)[1].strip()
    lists = re.split(r'if \(rSet.HasItem\(SID_FILTER_PROVIDER\)\)\s*\+\+nAdditional;', checks)
    if len(lists) != 2:
        raise ValueError('review provider test')
    groups = []
    for group in lists:
        pattern = r'if \( *rSet.GetItemState\( *(SID_\w+) *\) == SfxItemState::SET *\)\s*nAdditional\+\+;'
        if re.sub(pattern, '', group).strip():
            raise ValueError('review count expression')
        groups.append(re.findall(pattern, group))
    if sum(map(len, groups)) != 59:
        raise ValueError('review additional slots')
    probe = '''            sal_Int32 nAdditional=0;
            static constexpr sal_uInt16 before[] = {
                '''+',\n                '.join(groups[0])+'''
            };
            static constexpr sal_uInt16 after[] = {
                '''+',\n                '.join(groups[1])+'''
            };
            auto needMore = [&]() {
#ifdef DBG_UTIL
                return true;
#else
                return nProps == 0 && nAdditional == 0;
#endif
            };
            for (auto id : before)
            {
                if (!needMore())
                    break;
                if (rSet.GetItemState(id) == SfxItemState::SET)
                    ++nAdditional;
            }
            if (needMore() && rSet.HasItem(SID_FILTER_PROVIDER))
                ++nAdditional;
            for (auto id : after)
            {
                if (!needMore())
                    break;
                if (rSet.GetItemState(id) == SfxItemState::SET)
                    ++nAdditional;
            }

'''
    text = once(text, text[start:end], probe)
    marker = '            // check every formal argument of the method'
    return once(text, marker, '''#ifndef DBG_UTIL
            if (nProps)
                break;
#endif
'''+marker)


def outgoing(text):
    # Group only consecutive assignments with identical types, parent
    # policy and conversion. Keep special cases in place and in order.
    row = re.compile(
        r'^        if \( *const (Sfx\w+Item) *\*pItem = rSet.GetItemIfSet\( *(SID_\w+), false\) *\)\n'
        r'        \{\n            aSequ\[(s\w+)\] ((?:<<)?= pItem->GetValue\(\)) *;\n        \}\n', re.M)
    matches = list(row.finditer(text))
    groups = []
    for match in matches:
        if not groups or groups[-1][-1].end() != match.start() or groups[-1][0][1] != match[1]:
            groups.append([])
        groups[-1].append(match)
    for group in reversed(groups):
        if len(group) < 2:
            continue
        first = group[0]
        if any(m[4] != first[4] for m in group):
            raise ValueError('review item conversion')
        entries = ''.join('                {'+m[2]+', &'+m[3]+'},\n' for m in group)
        block = '''        {
            struct Field { TypedWhichId<'''+first[1]+'''> id; OUString const* key; };
            static constexpr Field fields[] = {
'''+entries+'''            };
            for (auto const& field : fields)
                if (auto pItem = rSet.GetItemIfSet(field.id, false))
                    aSequ[*field.key] '''+first[4]+''';
        }
'''
        text = text[:first.start()]+block+text[group[-1].end():]
    return text


def apply(src, dest):
    p = units[0]
    text = outgoing(count(incoming((src/p).read_text())))
    (dest/p).parent.mkdir(parents=True, exist_ok=True)
    (dest/p).write_text(text)


if __name__ == '__main__':
    apply(Path(sys.argv[1]), Path(sys.argv[1]))
