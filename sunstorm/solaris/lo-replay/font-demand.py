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


def discover(text):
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
