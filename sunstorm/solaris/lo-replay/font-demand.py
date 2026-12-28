"""SS2 font discovery and layout changes. Preserve font order and public ABI."""
from pathlib import Path
import sys

fonts = 'vcl/unx/generic/fontmanager/fontconfig.cxx'
glyphs = 'vcl/source/gdi/impglyphitem.cxx'


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)


def span(text, first, end, expected, replacement):
    a = text.index(first)
    b = text.index(end, a)
    if expected not in text[a:b]:
        raise ValueError(expected)
    return once(text, text[a:b], replacement)


def compare_faces(text):
    begin = text.index('    bool isPreviouslyDuplicateOrObsoleted(')
    end = text.index('\n}', begin)
    old = text[begin:end]
    # Review the comparison if upstream changes the ignored fields or order.
    ignored = ('FILE', 'CHARSET', 'CAPABILITY', 'FONTVERSION', 'INDEX', 'LANG', 'POSTSCRIPT_NAME')
    for suffix in ('A', 'B'):
        prefix = 'FcPatternDel(pTestPattern' + suffix + ', FC_'
        if tuple(line.strip()[len(prefix):-2] for line in old.splitlines()
                 if line.strip().startswith(prefix)) != ignored:
            raise ValueError('font comparison changed')
    return once(text, old, '''    bool ignoredFontAttribute251(const FcPattern* pattern, FcPatternIter& it)
    {
        const char* key = FcPatternIterGetObject(pattern, &it);
        return !strcmp(key, FC_FILE) || !strcmp(key, FC_CHARSET)
            || !strcmp(key, FC_CAPABILITY) || !strcmp(key, FC_FONTVERSION)
            || !strcmp(key, FC_INDEX) || !strcmp(key, FC_LANG)
            || !strcmp(key, FC_POSTSCRIPT_NAME);
    }

    bool equalFontValues251(const FcPattern* a, FcPatternIter& ia,
                            const FcPattern* b, FcPatternIter& ib)
    {
        if (strcmp(FcPatternIterGetObject(a, &ia), FcPatternIterGetObject(b, &ib)))
            return false;
        // FcPatternIterEqual in the bundled library compares encoded cache
        // offsets as pointers. GetValue canonicalizes each borrowed value.
        for (int i = 0;; ++i)
        {
            FcValue va, vb;
            FcResult ra = FcPatternIterGetValue(a, &ia, i, &va, nullptr);
            FcResult rb = FcPatternIterGetValue(b, &ib, i, &vb, nullptr);
            if (ra != FcResultMatch || rb != FcResultMatch)
                return ra == FcResultNoId && rb == FcResultNoId;
            if (!FcValueEqual(va, vb))
                return false;
        }
    }

    bool sameFace251(const FcPattern* a, const FcPattern* b)
    {
        if (a == b)
            return true;
        FcPatternIter ia, ib;
        FcPatternIterStart(a, &ia);
        FcPatternIterStart(b, &ib);
        bool left = FcPatternIterIsValid(a, &ia);
        bool right = FcPatternIterIsValid(b, &ib);
        // Fontconfig orders attributes by object ID. Only test the ignored
        // names if the current attributes differ.
        while (left || right)
        {
            if (left && right && equalFontValues251(a, ia, b, ib))
            {
                left = FcPatternIterNext(a, &ia);
                right = FcPatternIterNext(b, &ib);
                continue;
            }
            const bool skipLeft = left && ignoredFontAttribute251(a, ia);
            const bool skipRight = right && ignoredFontAttribute251(b, ib);
            if (!skipLeft && !skipRight)
                return false;
            if (skipLeft)
                left = FcPatternIterNext(a, &ia);
            if (skipRight)
                right = FcPatternIterNext(b, &ib);
        }
        return true;
    }

    bool isPreviouslyDuplicateOrObsoleted(FcFontSet const *pFSet, int i)
    {
        const FcPattern* a = pFSet->fonts[i];
        for (int j = i - 1; j >= 0; --j)
        {
            const FcPattern* b = pFSet->fonts[j];
            if (compareFontNames(a, b) != 0)
                break;
            if (sameFace251(a, b))
                return true;
        }
        return false;
    }''')



def render_options(text):
    # Only the private Unix Cairo backend uses these options. Keep the
    # match set and substitution patterns intact, including language data.
    anchor = '        rWrapper.m_aCachedFontOptions.cache(aKey, pResult);'
    return once(text, anchor, '''        // Matching is complete. SyncPattern supplies the actual filename,
        // face index, synthetic bold and variations before Cairo sees this.
        // Drop discovery metadata before duplicating into the options LRU.
        for (const char* key : { FC_CHARSET, FC_LANG, FC_CAPABILITY,
                                 FC_FULLNAME, FC_FULLNAMELANG, FC_FAMILYLANG,
                                 FC_STYLELANG, FC_POSTSCRIPT_NAME, FC_FONTVERSION,
                                 FC_FOUNDRY, FC_FONTFORMAT, FC_FILE, FC_INDEX,
                                 FC_EMBOLDEN, FC_FONT_VARIATIONS })
            FcPatternDel(pResult, key);
        rWrapper.m_aCachedFontOptions.cache(aKey, pResult);''')



def match_queries(text):
    # FcGetLangs enumerates the provider's compiled orthographies, independent
    # of the currently configured font directories. Keep no pattern or face.
    text = once(text, '#include <cstdio>', '#include <cstdio>\n#include <cstring>\n#include <string>')
    start = text.index('    OString mapToFontConfigLangTag(')
    end = text.index('\n    }', start)
    prior = text[start:end]
    body = once(prior, '        std::shared_ptr<FcStrSet> xLangSet(FcGetLangs(), FcStrSetDestroy);\n', '')
    for variable, count in [('sLangAttrib',3), ('sLang',1)]:
        check = 'FcStrSetMember(xLangSet.get(), reinterpret_cast<const FcChar8*>('+variable+'.getStr()))'
        if body.count(check) != count:
            raise ValueError('review Fontconfig language selection')
        body = body.replace(check, 'knownLanguage251('+variable+'.getStr())')
    text = once(text, prior, r'''    bool knownLanguage251(const char* tag)
    {
        // Pack the fixed Fontconfig vocabulary on first use. Release both
        // temporary handles before returning and retry failed initialization.
        static const std::string languages = [] {
            std::unique_ptr<FcStrSet, decltype(&FcStrSetDestroy)> set(FcGetLangs(), FcStrSetDestroy);
            if (!set)
                throw std::bad_alloc();
            std::unique_ptr<FcStrList, decltype(&FcStrListDone)> list(
                FcStrListCreate(set.get()), FcStrListDone);
            if (!list)
                throw std::bad_alloc();
            size_t bytes = 0;
            while (const auto* item = FcStrListNext(list.get()))
                bytes += std::strlen(reinterpret_cast<const char*>(item)) + 1;
            std::string result;
            result.reserve(bytes);
            FcStrListFirst(list.get());
            while (const auto* item = FcStrListNext(list.get()))
            {
                result.append(reinterpret_cast<const char*>(item));
                result.push_back('\0');
            }
            return result;
        }();
        const char* end = languages.data() + languages.size();
        for (const char* item = languages.data(); item != end; item += std::strlen(item) + 1)
            if (std::strcmp(item, tag) == 0)
                return true;
        return false;
    }

''' + body)
    # A successful FcFontSetMatch already returns one owned pattern.
    for method, anchor in [('Substitute', '    FcFontSet*  pSet = nullptr;'),
                           ('matchFont', '    if( pResult )')]:
        pos = text.index('PrintFontManager::'+method+'(')
        first = text.index(anchor, text.index('FcPattern* pResult = FcFontSetMatch(',pos))
        last = text.index('\n    }', text.index('        FcFontSetDestroy( pSet );',first))+6
        old = text[first:last]
        begin = old.index('        if( pSet->nfont > 0 )\n        {\n') + len('        if( pSet->nfont > 0 )\n        {\n')
        inside = old[begin:old.rindex('\n        }')]
        if (old.count('FcFontSetAdd( pSet, pResult );') != 1 or
                'pSet' in inside.replace('pSet->fonts[0]','') or 'pResult' in inside):
            raise ValueError('review single font match ownership')
        inside = '\n'.join(line[4:] if line.startswith('    ') else line
                           for line in inside.replace('pSet->fonts[0]', 'match251.get()').splitlines())
        text = once(text, old, '    if (FcPatternUniquePtr match251{pResult})\n    {\n'+inside+'\n    }')
    return text


def sort_faces(text):
    begin = text.index('    //Sort fonts so that fonts')
    end = text.index('    //See fdo#30729', begin)
    old = text[begin:end]
    if (old.count('compareFontNames(a, b)') != 1 or old.count('FC_FONTVERSION') != 2
            or 'return nVersionA > nVersionB;' not in old or 'return bHaveA > bHaveB;' not in old):
        raise ValueError('review font order')
    text = once(text, old, '''    // Borrow the immutable primary family only while ordering this set.
    // An explicit input position preserves application priority on ties.
    void sortFaces251(FcFontSet* set)
    {
        if (set->nfont < 2)
            return;
        struct Face
        {
            FcPattern* pattern;
            const char* family;
            int version;
            int position;
            bool versioned;
        };
        std::vector<Face> faces;
        faces.reserve(set->nfont);
        for (int i = 0; i < set->nfont; ++i)
        {
            FcPattern* p = set->fonts[i];
            FcChar8* name = nullptr;
            int version = 0;
            const bool named = FcPatternGetString(p, FC_FAMILY, 0, &name) == FcResultMatch;
            const bool versioned = FcPatternGetInteger(p, FC_FONTVERSION, 0, &version) == FcResultMatch;
            faces.push_back({p, named ? reinterpret_cast<const char*>(name) : nullptr,
                             version, i, versioned});
        }
        std::sort(faces.begin(), faces.end(), [](const Face& a, const Face& b) {
            if (a.family && b.family)
            {
                if (int order = strcmp(a.family, b.family))
                    return order < 0;
            }
            else if (a.family != b.family)
                return !a.family;
            if (a.versioned != b.versioned)
                return a.versioned;
            if (a.versioned && a.version != b.version)
                return a.version > b.version;
            return a.position < b.position;
        });
        for (int i = 0; i < set->nfont; ++i)
            set->fonts[i] = faces[i].pattern;
    }

''')
    return once(text, 'std::stable_sort(m_pFontSet->fonts,m_pFontSet->fonts+m_pFontSet->nfont,SortFont());',
                'sortFaces251(m_pFontSet);')


def missing_codes(text):
    text = once(text, '#include <rtl/strbuf.hxx>',
                '#include <rtl/strbuf.hxx>\n#include <rtl/ustrbuf.hxx>\n#include <optional>')
    text = once(text, '    bool isEmoji(sal_uInt32 nCurrentChar)', """    // Keep source UTF-16 spans. Allocate scratch only when the missing
    // characters occupy more than one disjoint interval.
    OUString remaining251(const OUString& input, const FcCharSet* coverage)
    {
        std::optional<OUStringBuffer> joined;
        sal_Int32 first = 0, last = 0;
        for (sal_Int32 i = 0; i < input.getLength();)
        {
            const sal_Int32 start = i;
            const auto c = input.iterateCodePoints(&i);
            if (FcCharSetHasChar(coverage, c) == FcTrue)
                continue;
            if (start != last)
            {
                if (last > first)
                {
                    if (!joined)
                        joined.emplace(last - first + (i - start));
                    joined->append(input.getStr() + first, last - first);
                }
                first = start;
            }
            last = i;
        }
        if (!joined)
            return first == 0 && last == input.getLength() ? input : input.copy(first, last - first);
        joined->append(input.getStr() + first, last - first);
        return joined->makeStringAndClear();
    }

    bool isEmoji(sal_uInt32 nCurrentChar)""")
    text = once(text, '        return u_hasBinaryProperty(nCurrentChar, UCHAR_EMOJI);',
                """        // ASCII digits, star and hash can start keycap sequences.
        if (nCurrentChar < 128)
            return nCurrentChar == '#' || nCurrentChar == '*'
                   || (nCurrentChar >= '0' && nCurrentChar <= '9');
        return u_hasBinaryProperty(nCurrentChar, UCHAR_EMOJI);""")
    restriction = text[text.index('    bool isImpossibleCodePointForLang('):
                       text.index('    OUString getExemplarLangTagForCodePoint(')]
    if [line.strip() for line in restriction.splitlines() if line.strip().startswith('case ')] != [
            'case USCRIPT_ORIYA:', 'case USCRIPT_TELUGU:', 'case USCRIPT_BENGALI:']:
        raise ValueError('review fallback language restrictions')
    text = once(text, '        //a non-default script is set, let\'s believe it',
                """        // Only Bengali, Oriya and Telugu have language restrictions here.
        if (currentChar < 0x980)
            return false;
        //a non-default script is set, let's believe it""")
    text = once(text, '        bool bIsImpossible = false;',
                """        if (eScript != USCRIPT_BENGALI && eScript != USCRIPT_ORIYA
            && eScript != USCRIPT_TELUGU)
            return false;
        bool bIsImpossible = false;""")
    text = once(text, 'getExemplarLangTagForCodePoint(sal_uInt32 currentChar)\n    {\n        if (isEmoji(currentChar))',
                'getExemplarLangTagForCodePoint(sal_uInt32 currentChar, bool emoji)\n    {\n        if (emoji)')
    text = span(text, '            //if the codepoint is impossible for this lang tag',
                '                aLangAttrib = mapToFontConfigLangTag(aLangTag);',
                'getExemplarLangTagForCodePoint(nCode)', """            const bool emoji = isEmoji(nCode);
            if (aLangAttrib.isEmpty() || isImpossibleCodePointForLang(aLangTag, nCode) || emoji)
            {
                aLangTag.reset(getExemplarLangTagForCodePoint(nCode, emoji));
""")
    text = span(text, '            std::unique_ptr<sal_uInt32[]> const pRemainingCodes',
                '            {\n                if (sStillMissing == rMissingCodes)',
                'EnableFontInstallation::get()', """            FcCharSet* codePoints;
            OUString sStillMissing;
            if (FcPatternGetCharSet(match251.get(), FC_CHARSET, 0, &codePoints) == FcResultMatch)
                sStillMissing = remaining251(rMissingCodes, codePoints);
            const bool unchanged = sStillMissing == rMissingCodes;
            if ((unchanged || !m_aCurrentRequests.empty()) && !Application::IsHeadlessModeEnabled()
                && officecfg::Office::Common::PackageKit::EnableFontInstallation::get())
""")
    text = once(text,'if (sStillMissing == rMissingCodes) //replaced nothing','if (unchanged)')
    return once(text, """                    for (sal_Int32 i = 0; i < nRemainingLen; ++i)
                    {
                        LanguageTag aOurTag(getExemplarLangTagForCodePoint(pRemainingCodes[i]));""",
                """                    for (sal_Int32 i = 0; i < rMissingCodes.getLength();)
                    {
                        const auto c = rMissingCodes.iterateCodePoints(&i);
                        LanguageTag aOurTag(getExemplarLangTagForCodePoint(c, isEmoji(c)));""")


def discover(text):
    text = missing_codes(match_queries(text))
    text = sort_faces(compare_faces(text))
    text = render_options(text)
    text = once(text, '            std::vector< lang_and_element > lang_and_elements;', '''            // One language/name pair cannot have a better match or aliases.
            FcChar8* secondLanguage = nullptr;
            if (FcPatternGetString(pPattern, elementlangtype, 1, &secondLanguage) != FcResultMatch)
                return eElementRes;
            std::vector< lang_and_element > lang_and_elements;''')
    text = once(text, '        FcFontSet* pFilteredSet = FcFontSetCreate();', '''        // Until the first rejection every earlier entry is an accepted prefix.
        // Leave the original intact for duplicate detection throughout the scan.
        FcFontSet* pFilteredSet = nullptr;
        auto retainPattern = [&](int index) {
            FcPattern* pattern = pFSet->fonts[index];
            FcPatternReference(pattern);
            FcFontSetAdd(pFilteredSet, pattern);
        };
        auto rejectPattern = [&](int index) {
            if (!pFilteredSet)
            {
                pFilteredSet = FcFontSetCreate();
                for (int j = 0; j < index; ++j)
                    retainPattern(j);
            }
        };''')
    a = text.index('        for( int i = 0; i < pFSet->nfont; i++ )', text.index('auto rejectPattern'))
    b = text.index('            // sort into known fonts', a)
    body = text[a:b]
    if body.count('continue;') != 3:
        raise ValueError('unexpected font rejection paths')
    text = once(text, body, body.replace('continue;', '{ rejectPattern(i); continue; }'))
    text = once(text, '''            FcPattern* pPattern = pFSet->fonts[i];
            FcPatternReference(pPattern);
            FcFontSetAdd(pFilteredSet, pPattern);''', '''            if (pFilteredSet)
                retainPattern(i);''')
    return once(text, '''        if (pFSet->nfont != pFilteredSet->nfont)
            rWrapper.replaceFontSet(pFilteredSet);
        else
            FcFontSetDestroy(pFilteredSet);''', '''        if (pFilteredSet)
            rWrapper.replaceFontSet(pFilteredSet);''')


def layout(text):
    text = once(text, 'void SalLayoutGlyphsCache::clear() { mCachedGlyphs.clear(); }', '''void SalLayoutGlyphsCache::clear()
{
    mLastTemporaryKey.reset();
    mLastTemporaryGlyphs.Invalidate();
    mLastSubstringKey.reset();
    mCachedGlyphs.clear();
}''')
    text = once(text, '''    bool resetLastSubstringKey = true;
    const sal_Unicode nbSpace = 0xa0; // non-breaking space
''', '')
    text = span(text, '        if (itWhole == mCachedGlyphs.end())',
                '        if (itWhole != mCachedGlyphs.end()', 'nOptLengthThreshold',
                '        // Reuse existing whole runs, but shape only requested ranges on misses.\n')
    text = span(text, '    if (resetLastSubstringKey)', '    std::shared_ptr<const vcl::text::TextLayoutCache>',
                'nbSpace', '\n')
    text = once(text, '\n            mLastSubstringKey.reset();\n', '\n')
    # A temporary is only guaranteed through the next cache operation.
    # Retain an identical keyed slice, but drop a stale slice or a fallback
    # layout before the next lookup, even if that lookup hits the LRU.
    text = once(text, '    GlyphsCache::const_iterator it = mCachedGlyphs.find(key);', '''
    if (!mLastTemporaryKey || !(*mLastTemporaryKey == key))
    {
        mLastTemporaryKey.reset();
        mLastTemporaryGlyphs.Invalidate();
    }
    GlyphsCache::const_iterator it = mCachedGlyphs.find(key);''')
    # Delay allocation until the cheap direction, range and break checks pass.
    text = once(text, '''    std::unique_ptr<SalLayoutGlyphsImpl> copy(new SalLayoutGlyphsImpl(*GetFont()));
    copy->SetFlags(GetFlags());
    if (empty())
        return copy.release();''', '''    if (empty())
        return clone();''')
    reserve = '    copy->reserve(std::min<size_t>(size(), length));'
    text = once(text, reserve+'\n', '')
    anchor = '    basegfx::B2DPoint zeroPoint'
    return once(text, anchor, '''    std::unique_ptr<SalLayoutGlyphsImpl> copy(new SalLayoutGlyphsImpl(*GetFont()));
    copy->SetFlags(GetFlags());
''' + reserve + '\n' + anchor)


def adapt(root):
    updates = {root/name: change((root/name).read_text())
               for name, change in ((fonts, discover), (glyphs, layout))}
    for path, content in updates.items():
        path.write_text(content)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))
