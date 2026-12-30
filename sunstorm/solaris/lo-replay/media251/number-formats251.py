# SPDX-License-Identifier: MPL-2.0
"""Keep scanner keywords, not a mapper and its locale tables, between edits."""

scanner = 'svl/source/numbers/zforscan.cxx'
mapper = 'i18npool/source/numberformatcode/numberformatcode'


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(('review number format source',before))
    return text.replace(before,after)


def scan(text):
    # Keep the private header and class layout shared by all scanner users.
    # InitKeywords publishes the ready flag only after this lookup succeeds.
    if text.count('xNFC') != 2 or 'SetDependentKeywords();\n    bKeywordsNeedInit = false;' not in text:
        raise ValueError('review scanner lifetime')
    text = once(text, '    xNFC = css::i18n::NumberFormatMapper::create(rCurrentLanguageData.GetComponentContext());\n','')
    return once(text, 'xNFC->getFormatCode(',
                'css::i18n::NumberFormatMapper::create(\n'
                '        mrCurrentLanguageData.GetComponentContext())->getFormatCode(')


def apply(src, out, control):
    text = (src/scanner).read_text()
    target = out/scanner
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('x') as stream:
        stream.write(text if control else scan(text))


def header(text):
    # The old FIFO evicts when size > 3 *before* inserting, so holds four.
    text = once(text,'#include <deque>','#include <array>')
    return once(text,'std::deque < FormatElementCacheItem > m_aFormatElementCache;',
                '''std::array<FormatElementCacheItem, 4> m_aFormatElementCache;
    unsigned m_used251 = 0;
    unsigned m_next251 = 0;''')


def formats(text):
    # The inline FIFO instantiates Sequence<FormatElement> earlier than
    # deque. Give GCC the public type before it chooses cache visibility.
    text = once(text, '#include <numberformatcode.hxx>',
                '#include <com/sun/star/i18n/FormatElement.hpp>\n#include "numberformatcode.hxx"')
    text = once(text, '#include <comphelper/sequence.hxx>', '#include <algorithm>')
    text = once(text, '''    for (const FormatElementCacheItem& item : m_aFormatElementCache)
    {
        if ( item.first == rLocale )
            return item.second;
    }''', '''    for (unsigned i = 0; i < m_used251; ++i)
    {
        const auto& item = m_aFormatElementCache[i];
        if (item.first == rLocale)
            return item.second;
    }''')
    text = once(text, '''    const int FORMATELEMENTCACHE_SIZE = 3;
    if ( m_aFormatElementCache.size() > FORMATELEMENTCACHE_SIZE )
        m_aFormatElementCache.pop_front();
    m_aFormatElementCache.emplace_back( rLocale, aFormatElementSequence );
    return m_aFormatElementCache.back().second;''','''    auto& item = m_aFormatElementCache[m_next251];
    item = FormatElementCacheItem(rLocale, std::move(aFormatElementSequence));
    m_next251 = (m_next251 + 1) % m_aFormatElementCache.size();
    if (m_used251 < m_aFormatElementCache.size())
        ++m_used251;
    return item.second;''')
    # Match the original usage conversion for unrecognised provider strings
    # too. Only zero can match a string outside the published usage names.
    start = '    std::vector<css::i18n::NumberFormatCode> aVec;'
    end = '    return comphelper::containerToSequence(aVec);'
    if text.count(start)!=2 or text.count(end)!=2 or 'return 0;\n}' not in text:
        raise ValueError('review map and bulk format methods')
    for filtered in (True,False):
        i = text.index(start)
        j = text.index(end,i)+len(end)
        body = text[i:j]
        if ('elementUsage == formatUsage' in body)!=filtered or any(
                body.count('rFormat.'+f)!=1 for f in
                ('formatUsage','formatType','formatCode','formatName','formatKey','formatIndex','isDefault')):
            raise ValueError('review number format conversion')
        prefix = '''    const OUString usage = mapElementUsageShortToString(formatUsage);
    auto accepts = [&](const css::i18n::FormatElement& row) {
        if (formatUsage == 0)
            return mapElementUsageStringToShort(row.formatUsage) == 0;
        return !usage.isEmpty() && row.formatUsage == usage;
    };
    const sal_Int32 count = std::count_if(aFormatSeq.begin(), aFormatSeq.end(), accepts);
''' if filtered else '    const sal_Int32 count = aFormatSeq.getLength();\n'
        skip = '        if (!accepts(row))\n            continue;\n' if filtered else ''
        usage = 'formatUsage' if filtered else 'mapElementUsageStringToShort(row.formatUsage)'
        body = prefix + '''    css::uno::Sequence<css::i18n::NumberFormatCode> result(count);
    auto* dest = result.getArray();
    for (const auto& row : aFormatSeq)
    {
''' + skip + '''        dest->Type = mapElementTypeStringToShort(row.formatType);
        dest->Usage = ''' + usage + ''';
        dest->Code = row.formatCode;
        dest->DefaultName = row.formatName;
        dest->NameID = row.formatKey;
        dest->Index = row.formatIndex;
        dest->Default = row.isDefault;
        ++dest;
    }
    return result;'''
        text = text[:i]+body+text[j:]
    return text
