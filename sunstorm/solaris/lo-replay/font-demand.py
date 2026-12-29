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



def option_storage(text):
    # A fixed ten-entry cache. Keep a single key per pattern and move only
    # the slot numbers on a hit. Drop the entire allocation on pressure.
    text = once(text, '#include <o3tl/lru_map.hxx>', '#include <unordered_map>')
    text = once(text, '#include <o3tl/hash_combine.hxx>\n', '')
    text = span(text, 'namespace std\n{\n\ntemplate <> struct hash<FontOptionsKey>',
                'namespace\n{\n\nstruct FcPatternDeleter', 'k.m_ePitch', '')
    text = span(text, '    o3tl::lru_map<FontOptionsKey,', 'private:\n    virtual OUString getCacheName',
                'lru_options_cache(10)', '''    static constexpr unsigned capacity = 10;
    // The pinned Cairo FT backend reads only index zero of these fields.
    // SyncPattern supplies the file, face index, bold and variations.
    // No match, charset, family strings or FcPattern survive in the LRU.
    struct RenderOptions {
        static constexpr const char* keys[] = {
            FC_EMBEDDED_BITMAP, FC_ANTIALIAS, FC_HINTING, FC_AUTOHINT,
            FC_VERTICAL_LAYOUT, FC_RGBA, FC_LCD_FILTER, FC_HINT_STYLE
        };
        unsigned present = 0;
        int values[8] = {};
        void* face = nullptr;

        explicit RenderOptions(const FcPattern* source = nullptr) {
            if (!source)
                return;
            for (unsigned i = 0; i < 8; ++i) {
                FcResult rc = i < 5 ? FcPatternGetBool(source, keys[i], 0, &values[i])
                                    : FcPatternGetInteger(source, keys[i], 0, &values[i]);
                if (rc == FcResultMatch)
                    present |= 1u << i;
            }
            // Fontconfig borrows FT_Face, including in a duplicate pattern.
            FcValue value;
            if (FcPatternGet(source, FC_FT_FACE, 0, &value) == FcResultMatch
                && value.type == FcTypeFTFace) {
                face = value.u.f;
                present |= 1u << 8;
            }
        }

        std::unique_ptr<FontConfigFontOptions> make() const {
            FcPatternUniquePtr copy(FcPatternCreate());
            if (!copy)
                throw std::bad_alloc();
            for (unsigned i = 0; i < 8; ++i) {
                if ((present & (1u << i)) &&
                    !(i < 5 ? FcPatternAddBool(copy.get(), keys[i], values[i])
                            : FcPatternAddInteger(copy.get(), keys[i], values[i])))
                    throw std::bad_alloc();
            }
            if (present & (1u << 8)) {
                FcValue value;
                value.type = FcTypeFTFace;
                value.u.f = face;
                if (!FcPatternAdd(copy.get(), FC_FT_FACE, value, FcTrue))
                    throw std::bad_alloc();
            }
            auto result = std::make_unique<FontConfigFontOptions>(copy.get());
            copy.release();
            return result;
        }
    };
    struct Entry {
        FontOptionsKey key;
        RenderOptions options;
    };
    struct Storage {
        Entry entries[capacity];
        unsigned char order[capacity];
        unsigned count = 0;

        Entry* touch(const FontOptionsKey& key, bool insert) {
            unsigned i = 0;
            while (i < count && !(entries[order[i]].key == key))
                ++i;
            unsigned slot;
            if (i < count)
                slot = order[i];
            else {
                if (!insert)
                    return nullptr;
                if (count == capacity)
                    slot = order[--i];
                else
                    slot = count++;
                entries[slot].key = key;
            }
            for (; i; --i)
                order[i] = order[i-1];
            order[0] = static_cast<unsigned char>(slot);
            return &entries[slot];
        }
    };
    std::unique_ptr<Storage> storage;

public:
    std::unique_ptr<FontConfigFontOptions> lookup(const FontOptionsKey& key)
    {
        auto entry = storage ? storage->touch(key, false) : nullptr;
        if (!entry)
            return nullptr;
        return entry->options.make();
    }

    std::unique_ptr<FontConfigFontOptions> cache(const FontOptionsKey& key, const FcPattern* pattern)
    {
        RenderOptions options(pattern);
        auto result = options.make();
        if (!storage)
            storage = std::make_unique<Storage>();
        storage->touch(key, true)->options = options;
        return result;
    }

''')
    text = once(text, 'lru_options_cache.clear();', 'storage.reset();')
    text = once(text, 'lru_options_cache.size()', 'storage ? storage->count : 0')
    # Keep both match and query patterns owned while allocating the cache.
    i = text.index('std::unique_ptr<FontConfigFontOptions> PrintFontManager::getFontOptions(')
    j = text.index('\n}', i)
    body = text[i:j]
    updated = once(body, 'FcPattern* pPattern = FcPatternCreate();',
                   '''FcPatternUniquePtr query251(FcPatternCreate());
    if (!query251)
        throw std::bad_alloc();
    FcPattern* pPattern = query251.get();''')
    updated = once(updated, '''        rWrapper.m_aCachedFontOptions.cache(aKey, pResult);
        pOptions.reset(new FontConfigFontOptions(pResult));''', '''        FcPatternUniquePtr result251(pResult);
        pOptions = rWrapper.m_aCachedFontOptions.cache(aKey, result251.get());''')
    return once(text, body, once(updated, '    // cleanup\n    FcPatternDestroy( pPattern );\n', ''))


def localized_names(text):
    text = once(text, 'typedef std::pair<FcChar8*, FcChar8*> lang_and_element;', '''// Cache only the comparison strings until FontCfgWrapper::clear().
struct UiNames251 {
    OString language, full;
    explicit UiNames251(const LanguageTag& tag)
        : language(OUStringToOString(tag.getLanguage().toAsciiLowerCase(), RTL_TEXTENCODING_UTF8))
        , full(language + "-" + OUStringToOString(tag.getCountry().toAsciiLowerCase(), RTL_TEXTENCODING_UTF8))
    {
        SAL_INFO_IF(!tag.isIsoLocale(), "vcl.fonts", "localizedsorter::bestname - not an ISO locale");
    }
    int rank(const FcChar8* raw) const {
        const char* code = reinterpret_cast<const char*>(raw);
        return full == code ? 3 : language == code ? 2 : rtl_str_compare(code, "en") == 0 ? 1 : 0;
    }
};''')
    text = span(text, '    void cacheLocalizedFontNames(', '\n};',
                'std::unique_ptr<LanguageTag> m_pLanguageTag;', '    std::unique_ptr<UiNames251> uiNames251;')
    text = once(text, 'm_pLanguageTag.reset();', 'uiNames251.reset();')
    start = text.index('namespace\n{\n    FcChar8* bestname(')
    end = text.index('\nvoid FontCfgWrapper::clear()', start)
    old = text[start:end]
    for anchor in ['sFullMatch == pLang','sLangMatch == pLang','rtl_str_compare( pLang, "en")',
                   'std::reverse(lang_and_elements', 'm_aFontNameToLocalized[', 'm_aLocalizedToCanonical[',
                   'GetRealUILanguageTag()', 'rtl_str_compare(elementtype, FC_FAMILY)']:
        if old.count(anchor) != 1:
            raise ValueError(('review localized font names', anchor))
    return once(text, old, '''FcResult FontCfgWrapper::LocalizedElementFromPattern(FcPattern const* pattern, FcChar8** element,
                                                     const char* type, const char* langType)
{
    FcResult status = FcPatternGetString(pattern, type, 0, element);
    if (status != FcResultMatch)
        return status;
    FcChar8 *firstLang, *lang, *name;
    if (FcPatternGetString(pattern, langType, 0, &firstLang) != FcResultMatch
        || FcPatternGetString(pattern, langType, 1, &lang) != FcResultMatch
        || FcPatternGetString(pattern, type, 1, &name) != FcResultMatch)
        return status;

    if (!uiNames251)
        uiNames251 = std::make_unique<UiNames251>(SvtSysLocaleOptions().GetRealUILanguageTag());
    const bool family = rtl_str_compare(type, FC_FAMILY) == 0;
    FcChar8* original = *element;
    int best = uiNames251->rank(firstLang);
    // Later equal ranks win, exactly as in the reversed Fontconfig list.
    // Only family lookups with distinct names need an alias collection.
    std::vector<FcChar8*> aliases;
    int index = 2;
    do {
        int score = uiNames251->rank(lang);
        if (score >= best) {
            best = score;
            *element = name;
        }
        if (family && rtl_str_compare(reinterpret_cast<const char*>(name),
                                     reinterpret_cast<const char*>(original)) != 0)
            aliases.push_back(name);
    } while (FcPatternGetString(pattern, langType, index, &lang) == FcResultMatch
             && FcPatternGetString(pattern, type, index++, &name) == FcResultMatch);

    if (!aliases.empty()) {
        OString localized(reinterpret_cast<const char*>(*element));
        for (const auto alias : aliases) {
            const char* key = reinterpret_cast<const char*>(alias);
            if (localized != key)
                m_aFontNameToLocalized[OString(key)] = localized;
        }
        OString canonical(reinterpret_cast<const char*>(original));
        if (canonical != localized) {
            m_aFontNameToLocalized[canonical] = localized;
            m_aLocalizedToCanonical[localized] = canonical;
        }
    }
    return status;
}
''')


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
    text = localized_names(option_storage(text))
    text = once(text, '    void replaceFontSet(FcFontSet* pFilteredFontSet);\n', '')
    text = span(text, 'void FontCfgWrapper::replaceFontSet(', 'FontCfgWrapper::~FontCfgWrapper()',
                'FcFontSetDestroy(m_pFontSet);', '')
    text = once(text, '        FcFontSet* pFilteredSet = FcFontSetCreate();', '''        // All prior faces, including rejected ones, participate in duplicate
        // detection. Compact our private pointer array only after the scan.
        unsigned char local[16] = {};
        std::unique_ptr<unsigned char[]> extra;
        unsigned char* rejected = local;
        auto rejectPattern = [&](int index) {
            if (pFSet->nfont > 128 && !extra) {
                extra = std::make_unique<unsigned char[]>((unsigned(pFSet->nfont) + 7) / 8);
                rejected = extra.get();
            }
            rejected[index / 8] |= 1u << (index % 8);
        };''')
    a = text.index('        for( int i = 0; i < pFSet->nfont; i++ )', text.index('auto rejectPattern'))
    b = text.index('            // sort into known fonts', a)
    body = text[a:b]
    if body.count('continue;') != 3:
        raise ValueError('unexpected font rejection paths')
    text = once(text, body, body.replace('continue;', '{ rejectPattern(i); continue; }'))
    text = once(text, '''            FcPattern* pPattern = pFSet->fonts[i];
            FcPatternReference(pPattern);
            FcFontSetAdd(pFilteredSet, pPattern);''', '')
    return once(text, '''        if (pFSet->nfont != pFilteredSet->nfont)
            rWrapper.replaceFontSet(pFilteredSet);
        else
            FcFontSetDestroy(pFilteredSet);''', '''        if (nFonts != pFSet->nfont) {
            int out = 0;
            for (int i = 0; i < pFSet->nfont; ++i) {
                if (rejected[i / 8] & (1u << (i % 8)))
                    FcPatternDestroy(pFSet->fonts[i]);
                else
                    pFSet->fonts[out++] = pFSet->fonts[i];
            }
            pFSet->nfont = out;
        }''')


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
