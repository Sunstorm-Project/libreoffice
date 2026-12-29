# SPDX-License-Identifier: MPL-2.0
"""Build private document lookups from the upstream initializers."""
from hashlib import sha256
import re


def change(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(('review desktop format lookup', old))
    return text.replace(old, new)


def styles(text):
    start = text.index('const std::map<OUString, sal_Int16> CellFieldToIndex')
    stop = text.index('SvxTableStylesImport::SvxTableStylesImport', start)
    raw = text[start:stop]
    columns = re.split(r'const std::map<[^>]+> \w+\s*= ', raw)
    if len(columns) != 4 or columns[0]:
        raise ValueError('review table style maps')

    def parse(column, reverse=False):
        string = r'u"([a-z-]+)"_ustr'
        key = r'([A-Z_]+)'
        a, b = (key, string) if reverse else (string, key)
        pair = r'\{ '+a+', '+b+r' \}'
        if not re.fullmatch(r'\{ '+pair+'(?:,\\s*'+pair+r'){15} \};\s*', column):
            raise ValueError('review table style fields')
        pairs = re.findall(pair, column)
        if any(len(set(items)) != 16 for items in zip(*pairs)):
            raise ValueError('nonunique table style fields')
        return dict((y,x) if reverse else (x,y) for x,y in pairs)

    names = parse(columns[1])
    tokens = parse(change(columns[3], ',\n        { OUString(), XML_TOKEN_END }', ''))
    if names != parse(columns[2], True) or names.keys() != tokens.keys():
        raise ValueError('inconsistent table style maps')
    # The first export loop follows std::map string order. The second
    # follows field numbers, which are independent of declaration order.
    rows = ''.join(f'        {{ u"{key}"_ustr, {names[key]}, {tokens[key]} }},\n'
                   for key in sorted(names))
    text = change(text, raw, '''namespace {
struct TableField251 {
    OUString name;
    sal_Int16 index;
    XMLTokenEnum token;
};
const auto& fields251()
{
    static const TableField251 rows[] = {
''' + rows + '''    };
    return rows;
}

const TableField251* findField251(const OUString& name)
{
    for (const auto& row : fields251())
        if (row.name == name)
            return &row;
    return nullptr;
}

const TableField251& fieldAt251(sal_Int16 index)
{
    for (const auto& row : fields251())
        if (row.index == index)
            return row;
    throw std::out_of_range("map::at");
}
}

''')
    text = change(text, '#include <editeng/adjustitem.hxx>', '#include <stdexcept>\n#include <editeng/adjustitem.hxx>')
    text = change(text, 'CellStyleNameMap.begin(), CellStyleNameMap.end()',
                  'std::begin(fields251()), std::end(fields251())')
    text = change(text, 'pair.second == nLocalName', 'pair.token == nLocalName')
    text = change(text, 'it != CellStyleNameMap.end() && it->second != XML_TOKEN_END',
                  'it != std::end(fields251()) && it->token != XML_TOKEN_END')
    text = change(text, 'maTableTemplate[it->first]', 'maTableTemplate[it->name]')
    text = change(text, '''auto fieldIt = CellFieldToIndex.find(sFieldName);
                if (fieldIt != CellFieldToIndex.end())
                    pData->SetField(fieldIt->second,''', '''if (auto field = findField251(sFieldName))
                    pData->SetField(field->index,''')
    text = change(text, '''auto it = CellFieldToIndex.begin();
            while (it != CellFieldToIndex.end())''', 'for (const auto& field : fields251())')
    text = change(text, '+ "." + it->first;', '+ "." + field.name;', 2)
    text = change(text, '''GetField(it->second), sStyleName, sParentName);
                it++;''', 'GetField(field.index), sStyleName, sParentName);')
    text = change(text, '        OUString sCellStyleName\n',
                  '        const auto& field = fieldAt251(i);\n        OUString sCellStyleName\n')
    text = change(text, 'CellStyleNameMap.at(IndexToCellField.at(i))', 'field.token', 2)
    text = change(text, 'IndexToCellField.at(i)', 'field.name')
    text = change(text, 'pParentField = pParent->GetField(CellFieldToIndex.at(sFieldName));',
                  '''auto field = findField251(sFieldName);
                if (!field)
                    throw std::out_of_range("map::at");
                pParentField = pParent->GetField(field->index);''')
    if re.search('CellFieldToIndex|IndexToCellField|CellStyleNameMap', text):
        raise ValueError('unconverted table style lookup')
    return text


def numbers(text):
    for key, size, result, arg in [('tblDBNumToNatNum', 4, 'nNatNum', 'nDBNum'),
                                   ('tblNatNumToDBNum', 9, 'nDBNum', 'nNatNum')]:
        start = text.index('const std::map<LanguageType, std::array<sal_uInt8, '+str(size)+'>> '+key)
        end = text.index(';', start)+1
        raw = text[start:end]
        text = change(text, raw, '')
        # Preserve the primary-language dispatch and the separate date rules.
        rows = re.findall(r'\{ primary\((LANGUAGE_[A-Z]+)\),\s+\{ ([\d, ]+) \} \}', raw)
        if ([k for k, _ in rows] != ['LANGUAGE_CHINESE','LANGUAGE_JAPANESE','LANGUAGE_KOREAN']
                or raw.count('{') != 7 or any(len(v.split(',')) != size for _,v in rows)):
            raise ValueError('review number conversion table')
        lookup = '            auto const it = '+key+'.find(eLang);\n            if (it != '+key+'.end())\n                '+result+' = it->second['+arg+' - 1];'
        text = change(text, lookup, '\n'.join(
            f'''            if (eLang == primary({lang}))
            {{
                static constexpr sal_uInt8 row[{size}] = {{ {values} }};
                return row[{arg} - 1];
            }}''' for lang, values in rows))
    return text


def graphics(text):
    # Preserve upstream aliases (including NativePdf's translation key).
    for name, enum, argument, count in (
            ('constGfxTypeToExtension','GfxLinkType','eType',11),
            ('constVectorGraphicTypeToExtension','VectorGraphicDataType','eType',3),
            ('constGfxTypeToString','GfxLinkType','pGfxLink->GetType()',11)):
        label = argument != 'eType'
        first = text.index('const auto '+name+' = frozen::make_unordered_map<'+enum+', ')
        last = text.index('});', first)+3
        table = text[first:last]
        rows = re.findall(r'^    \{ ('+enum+r'::\w+), (\w+|u"[a-z]+"_ustr) \},$', table, re.M)
        if len(rows)!=count or table.count('{')!=count+1:
            raise ValueError(('review image format table',name))
        text = change(text, table, '')
        first = text.index('        '+('' if label else 'const ')+'auto iter = '+name+'.find('+argument+');')
        last = text.index('\n    }', first)
        body = text[first:last]
        expected = ('return SvxResId(iter->second);' if label else 'rExtension = iter->second;')
        if name+'.end()' not in body or expected not in body or text.count(name)!=2:
            raise ValueError(('review image lookup',name))
        other = 'break;' if label else body.split('        else\n            ')[1]
        cases = ''.join(f'            case {kind}: '+(f'return SvxResId({value});' if label
                        else f'rExtension = {value}; break;')+'\n' for kind,value in rows)
        text = change(text, body, '        switch ('+argument+')\n        {\n'+cases+
                      '            default: '+other+'\n        }')
    return text


def previews(text):
    first = text.index('class StylePreviewCache\n')
    stop = text.index('StylePreviewCache::gJsonIdleClear;')+len('StylePreviewCache::gJsonIdleClear;')
    # In this revision the private JSON cache has no writers or readers.
    # Any change to the lifetime protocol needs review before discarding it.
    if sha256(text[first:stop].encode()).hexdigest()!='23f0486dcd4ceb4e268d755c22e7dfc28b9df6463b0146c4c0d1b4ac491f3b13':
        raise ValueError('review style preview invalidation')
    text = change(text, text[first:stop], '''class StylePreviewCache
{
    static inline int clients = 0;
public:
    static std::map<OUString, Bitmap>& Get()
    {
        static std::map<OUString, Bitmap> previews;
        return previews;
    }
    static void RegisterClient() { ++clients; }
    static void UnregisterClient()
    {
        if (!--clients)
            Get().clear();
    }
};''')
    text = change(text,'StylePreviewCache::ClearCache(true);','StylePreviewCache::Get().clear();')
    return change(text,'return StylePreviewCache::Get()[rStyle.translatedName];','return aFound->second;')


formats = {'svx/source/table/tablestylesparser.cxx':styles,
           'svl/source/numbers/zformat.cxx':numbers,
           'svx/source/core/graphichelper.cxx':graphics,
           'svx/source/tbxctrls/StylesPreviewWindow.cxx':previews}
