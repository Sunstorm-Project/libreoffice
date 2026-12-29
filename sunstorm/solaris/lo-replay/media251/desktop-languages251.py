# SPDX-License-Identifier: MPL-2.0
"""Keep built-in language IDs and UTF-8 display keys separate on SPARC."""
import re

unit = 'svtools/source/misc/langtab.cxx'


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(('review language lookup', old))
    return text.replace(old, new)


def catalog(header):
    head, body = header.split('const std::pair<TranslateId, LanguageType> STR_ARR_SVT_LANGUAGE_TABLE[] =\n{\n')
    body, tail = body.split('\n};')
    if ('#define NC_(Context, String) TranslateId(Context, u8##String)' not in head
            or tail.strip() != '/* vim:set shiftwidth=4 softtabstop=4 expandtab: */'):
        raise ValueError('review language resource declaration')
    ids, offsets, names = [], [], []
    pos = 0
    for line in body.splitlines():
        match = re.fullmatch(r'    \{ NC_\("STR_ARR_SVT_LANGUAGE_TABLE", "([^"\\\x00]+)"\) *, (LANGUAGE_[A-Z0-9_]+) \},?', line)
        if not match:
            raise ValueError(('review language entry', line))
        label, key = match.groups()
        ids.append(key)
        offsets.append(str(pos))
        names.append('    u8"'+label+r'\0"')
        pos += len(label.encode('utf-8')) + 1
    if not ids or pos > 65535:
        raise ValueError('review language directory capacity')
    return '''#include <iterator>
#include <memory>
#include <mutex>
#include <unotools/resmgr.hxx>

namespace {
// Generated in resource order. ID-only callers touch no translation
// strings. Offsets avoid two relocated pointers per built-in language.
constexpr LanguageType languages251[] = {
    '''+',\n    '.join(ids)+'''
};
constexpr sal_uInt32 builtins251 = std::size(languages251);
constexpr sal_uInt16 offsets251[] = {
    '''+', '.join(offsets)+'''
};
constexpr char8_t labels251[] =
'''+'\n'.join(names)+''';
static_assert(std::size(offsets251) == builtins251);
static_assert(sizeof(labels251) == '''+str(pos+1)+''');
}'''


def adapt(text, header):
    text = once(text, '#include <langtab.hrc>', catalog(header))
    text = once(text, '    std::vector<std::pair<OUString, LanguageType>> m_aStrings;', '''    // Only configured and dynamically registered languages need mutable rows.
    std::vector<std::pair<OUString, LanguageType>> m_aStrings;
    struct Block251 {
        OUString names[16];
        unsigned ready = 0;
    };
    mutable std::unique_ptr<Block251> blocks251[(builtins251 + 15) / 16];
    mutable std::mutex guard251;
    std::locale locale251;
    unsigned revision251 = 0;

    const OUString& name251(sal_uInt32 pos) const
    {
        if (pos >= builtins251)
            return m_aStrings[pos - builtins251].first;
        auto& block = blocks251[pos / 16];
        const unsigned slot = pos % 16;
        const unsigned mask = 1u << slot;
        std::unique_lock lock(guard251);
        while (!block || !(block->ready & mask)) {
            // Resource hooks can re-enter. Publish only a successful translation
            // for the UI locale captured when the table was built.
            auto locale = locale251;
            auto revision = revision251;
            lock.unlock();
            OUString label = Translate::get(
                TranslateId("STR_ARR_SVT_LANGUAGE_TABLE", labels251 + offsets251[pos]), locale);
            lock.lock();
            if (revision != revision251)
                continue;
            if (!block)
                block = std::make_unique<Block251>();
            if (!(block->ready & mask)) {
                block->names[slot] = std::move(label);
                block->ready |= mask;
            }
        }
        return block->names[slot];
    }''')
    text = once(text, '        return (nIndex < m_aStrings.size()) ? m_aStrings[nIndex].second : LANGUAGE_DONTKNOW;',
                '''        if (nIndex < builtins251)
            return languages251[nIndex];
        nIndex -= builtins251;
        return (nIndex < m_aStrings.size()) ? m_aStrings[nIndex].second : LANGUAGE_DONTKNOW;''')
    text = once(text, '        const size_t nItems = m_aStrings.size();',
                '''        for (sal_uInt32 i = 0; i < builtins251; ++i)
            if (languages251[i] == nValue)
                return i;
        const size_t nItems = m_aStrings.size();''')
    text = once(text, 'if (m_aStrings[i].second == nValue)\n                return i;',
                      'if (m_aStrings[i].second == nValue)\n                return builtins251 + i;')
    text = once(text, '''    for (const auto& [rResId, rType] : STR_ARR_SVT_LANGUAGE_TABLE)
    {
        m_aStrings.emplace_back(SvtResId(rResId), rType);
    }''', '''    auto locale = SvtResLocale();
    {
        std::lock_guard lock(guard251);
        locale251 = locale;
        ++revision251;
        for (auto& block : blocks251)
            block.reset();
    }''')
    text = once(text, 'return m_aStrings[nPos].first;', 'return name251(nPos);')
    text = once(text, 'if (m_aStrings[i].first == rStr)', 'if (name251(i) == rStr)')
    return once(text, 'return m_aStrings.size();', 'return builtins251 + m_aStrings.size();')


def apply(src, out, control):
    path = out/unit
    path.parent.mkdir(parents=True, exist_ok=True)
    text = (src/unit).read_text()
    if not control:
        resource = (src/'svtools/source/misc/svtresid.cxx').read_text()
        if 'OUString SvtResId(TranslateId aId) { return Translate::get(aId, SvtResLocale()); }' not in resource:
            raise ValueError('review resource translation contract')
        text = adapt(text, (src/'svtools/inc/langtab.hrc').read_text())
    with path.open('x') as stream:
        stream.write(text)
