# SPDX-License-Identifier: MPL-2.0
"""Store the exact built-in fallback spellings without populating runtime language maps."""
from hashlib import sha256
from pathlib import Path
import re


def catalog(data, aliases, reserved):
    names = data.splitlines()
    if not names or names != sorted(set(names)) or data != b''.join(n+b'\n' for n in names):
        raise ValueError('expected complete sorted language enumeration')
    if len(data) > 65535 or any(not re.fullmatch(rb'[A-Za-z0-9-]+', n) for n in names):
        raise ValueError('review language spelling storage')
    ids = {}
    for row in aliases.splitlines():
        tag, n = row.split()
        if tag not in names or tag in ids or not 0 < int(n) < 65536:
            raise ValueError('review canonical language ID')
        ids[tag] = int(n)
    names.sort(key=bytes.lower)
    if not ids or len(set(n.lower() for n in names)) != len(names):
        raise ValueError('ambiguous language spelling')
    keys = [int(n) for n in reserved.splitlines()]
    if (not keys or keys != sorted(set(keys)) or keys[0] <= 0 or keys[-1] >= 65536
            or not set(ids.values()).issubset(keys)):
        raise ValueError('review reserved language IDs')
    entries = '\n'.join('        '+','.join(map(str, keys[i:i+16]))+','
                        for i in range(0,len(keys),16))
    codes = [ids.get(name,0) for name in names]
    numbers = '\n'.join('        '+','.join(map(str, codes[i:i+16]))+','
                        for i in range(0,len(codes),16))
    offsets = [0]
    for name in names:
        offsets.append(offsets[-1] + len(name))
    text = b''.join(names).decode('ascii')
    literals = '\n'.join('        "'+text[i:i+80]+'"' for i in range(0, len(text), 80))
    directory = '\n'.join('        '+','.join(map(str, offsets[i:i+16]))+','
                          for i in range(0, len(offsets), 16))
    return '''static bool registered251 = false; // protected by theMutex()
static bool reservedId251(LanguageType id)
{
    static constexpr unsigned short keys[] = {
''' + entries + '''
    };
    return std::binary_search(std::begin(keys),std::end(keys),static_cast<sal_uInt16>(id));
}
static unsigned spelling251(std::u16string_view value, bool exact)
{
    static constexpr char text[] =
''' + literals + ''';
    static constexpr unsigned short offsets[] = {
''' + directory + '''
    };
    static constexpr unsigned short codes[] = {
''' + numbers + '''
    };
    auto fold = [](char16_t c) { return c >= u'A' && c <= u'Z' ? c+32 : int(c); };
    unsigned first = 0, end = sizeof(offsets) / sizeof(offsets[0]) - 1;
    while (first < end)
    {
        unsigned mid = first + (end - first) / 2;
        unsigned start = offsets[mid], len = offsets[mid+1] - start;
        unsigned i = 0;
        while (i < len && i < value.size() && fold(value[i]) == fold(text[start+i]))
            ++i;
        if (i == len && i == value.size())
        {
            if (!exact) return codes[mid];
            for (unsigned j = 0; j < len; ++j)
                if (value[j] != char16_t(text[start+j])) return 0;
            return 1;
        }
        if (i == len || (i < value.size() && fold(value[i]) > fold(text[start+i])))
            first = mid + 1;
        else
            end = mid;
    }
    return 0;
}

'''


def replace(source, lookup):
    a = source.index('typedef std::unordered_set< OUString > KnownTagSet;')
    b = source.index('namespace {\nstruct compareIgnoreAsciiCaseLess', a)
    if sha256(source[a:b].encode()).hexdigest() != 'c2b1b63032ae7400325bce559fe8e72877365ffbd6ecd793d8ab6ce93eea3fbd':
        raise ValueError('review host enumeration against upstream getKnowns')
    old = '''                const KnownTagSet& rKnowns = getKnowns();
                if (rKnowns.find( maBcp47) != rKnowns.end())'''
    if source.count(old) != 1:
        raise ValueError('review known-language decision')
    source = (source[:a] + lookup + source[b:]).replace(old, '''                {
                    std::unique_lock guard251(theMutex());
                    registered251 = true;
                }
                if (spelling251(maBcp47, true))''')
    def before(token, code):
        nonlocal source
        if source.count(token) != 1:
            raise ValueError('review language map access '+token)
        source = source.replace(token, code+token)
    before('LanguageTag::ImplPtr LanguageTag::registerImpl() const', '''// The old enumeration also populated the case-insensitive language
// map. Materialize only a matching built-in, preserving prior overrides.
// Map operations and recursive construction share the existing mutex.
static void prepareName251(MapBcp47& names, const OUString& text)
{
    if (registered251 && names.find(text) == names.end())
        if (auto id = spelling251(text, false))
            (void)LanguageTag(LanguageType(static_cast<sal_uInt16>(id))).getFallbackStrings(true);
}

''')
    before('        MapBcp47::const_iterator it( rMap.find( maBcp47));',
           '        prepareName251(rMap,maBcp47);\n')
    before('                ::std::pair< MapBcp47::const_iterator, bool > insCanon(',
           '                prepareName251(rMap,pImpl->maBcp47);\n')
    before('            const MapLangID& rMapLangID = theMapLangID();',
           '''            if (registered251 && reservedId251(nRegisterID)
                && theMapLangID().find(nRegisterID) == theMapLangID().end())
                (void)LanguageTag(nRegisterID).getFallbackStrings(true);
''')
    before('    const MapLangID& rMapLangID = theMapLangID();\n    MapLangID::const_iterator itID(',
           '''    std::unique_lock guard251(theMutex());
    if (registered251 && reservedId251(nRegisterID)
        && theMapLangID().find(nRegisterID) == theMapLangID().end())
        (void)LanguageTag(nRegisterID).getFallbackStrings(true);
''')
    return source


if __name__ == '__main__':
    path = Path('tag251.cxx')
    lookup = catalog(Path('known-tags251.txt').read_bytes(), Path('known-ids251.txt').read_bytes(),
                     Path('reserved-ids251.txt').read_bytes())
    path.write_text(replace(path.read_text(), lookup))
