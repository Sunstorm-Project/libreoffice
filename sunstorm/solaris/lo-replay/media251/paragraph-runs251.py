# SPDX-License-Identifier: MPL-2.0
"""Avoid service and bidi setup for paragraphs with known script and direction."""
from hashlib import sha256
from pathlib import Path

scanner = 'i18nutil/source/utility/scriptchangescanner.cxx'
engine = 'editeng/source/editeng/impedit2.cxx'


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review paragraph scan: '+old[:60])
    return text.replace(old, new)


# No tab, field marker, paragraph separator, directional control, non-ASCII
# code point or surrogate is admitted. ASCII space is WEAK in GetScriptClass.
plain = """static bool printableLtr251(const OUString& text, sal_Int32 level, bool& strong)
{
    if (level != 0 || text.isEmpty())
        return false;
    for (sal_Int32 i = 0; i < text.getLength(); ++i)
    {
        const auto ch = text[i];
        if (ch < 0x20 || ch > 0x7e)
            return false;
        strong |= ch != 0x20;
    }
    return true;
}

"""


def directions(text):
    # Keep the scanner interface, including reset and post-end Peek.
    # Avoid a second class/vtable and never treat an ICU failure as ASCII.
    text = once(text, 'class IcuDirectionChangeScanner :', plain+'class IcuDirectionChangeScanner :')
    text = once(text, '    UBiDi* m_pBidi;', '''    UBiDi* m_pBidi = nullptr;
    bool m_bPlain251 = false;''')
    marker = '        UErrorCode nError = U_ZERO_ERROR;'
    text = once(text, marker, '''        bool strong = false;
        if (printableLtr251(rText, nInitialDirection, strong))
        {
            m_bPlain251 = true;
            Reset();
            return;
        }
''' + marker)
    text = once(text, 'override { ubidi_close(m_pBidi); }',
                'override { if (m_pBidi) ubidi_close(m_pBidi); }')
    text = once(text, '        m_nCurrIndex = 0;', '''        if (m_bPlain251)
        {
            m_stCurr = { 0, m_rText.getLength(), 0, false };
            m_bAtEnd = false;
            return;
        }
        m_nCurrIndex = 0;''')
    text = once(text, '        return ubidi_getLevelAt(m_pBidi, nIndex);',
                '        return m_bPlain251 ? 0 : ubidi_getLevelAt(m_pBidi, nIndex);')
    # Only the first non-weak character contributes to the initial script.
    return once(text, '''            if (m_nPrevScript == css::i18n::ScriptType::WEAK)
            {
                m_nPrevScript = nScript;
            }''', '''            if (nScript != css::i18n::ScriptType::WEAK)
            {
                m_nPrevScript = nScript;
                break;
            }''')


def paragraphs(text):
    start = text.index('void ImpEditEngine::InitScriptTypes(')
    end = text.index('\n}', start)
    body = text[start:end]
    init = '    uno::Reference < i18n::XBreakIterator > _xBI( ImplGetBreakIterator() );'
    body = once(body, init, '    uno::Reference < i18n::XBreakIterator > _xBI;')
    body = once(body, '    while ( pField )', '''    const bool hasFields251 = pField != nullptr;
    while ( pField )''')
    body = once(body, '            short nFldScriptType =', '''            if (!_xBI.is())
                _xBI = ImplGetBreakIterator();
            short nFldScriptType =''')
    body = once(body, '    while (pScriptHint)', '''    const bool hasHints251 = pScriptHint != nullptr;
    while (pScriptHint)''')
    anchor = '    auto pDirScanner = i18nutil::MakeDirectionChangeScanner(aText, nInitialBidiLevel);'
    body = once(body, anchor, '''    // Fields can substitute a different character for script analysis.
    // Style hints can override weak characters. Keep both on the full path.
    bool strong251 = false;
    if (!hasFields251 && !hasHints251 && printableLtr251(aText, nInitialBidiLevel, strong251))
    {
        const auto script = strong251 ? i18n::ScriptType::LATIN
            : SvtLanguageOptions::GetI18NScriptTypeOfLanguage(GetDefaultLanguage());
        rTypes.emplace_back(script, 0, aText.getLength());
        auto& directions = pParaPortion->getWritingDirectionInfos();
        if (directions.empty())
            directions.emplace_back(0, 0, aText.getLength());
        return;
    }
''' + anchor)
    return text[:start]+plain+body+text[end:]


def apply(src, changed, control=False):
    path = src/scanner
    if sha256((path.parent/'scriptclass.cxx').read_bytes()).hexdigest() != 'aba25d4c92d73f34b41211bcb242e9ceee155a2e7f5965a67ad279fd6b83275e':
        raise ValueError('review basic Latin script classes')
    target = changed/scanner
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('x') as out:
        text = path.read_text()
        out.write(text if control else directions(text))
