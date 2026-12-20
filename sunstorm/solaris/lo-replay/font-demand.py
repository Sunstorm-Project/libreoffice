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



def discover(text):
    text = compare_faces(text)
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
