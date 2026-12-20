"""Adapt the private Cairo text source after the 8-bit X synchronization change."""
from pathlib import Path
import sys


def transform(text):
    def change(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ValueError('review Cairo layout near ' + old[:64])
        text = text.replace(old, new)

    change('#include <deque>', '#include <deque>\n#include "glyph-run251.hxx"')
    change('''    bool hasRotation(int nRotation)
    {
      return nRotation != 0;
    }

''', '')
    change('''    std::vector<cairo_glyph_t> cairo_glyphs;
    std::vector<int> glyph_extrarotation;
    cairo_glyphs.reserve( 256 );''', '''    GlyphRun251 cairo_glyphs;
    const size_t total251 = rLayout.GlyphsImpl().size();''')
    change('        glyph_extrarotation.push_back(bVertical ? 1 : 0);\n', '')
    change('cairo_glyphs.push_back(aGlyph);',
           'cairo_glyphs.append(aGlyph, bVertical, total251);')
    change('!glyph_extrarotation.back()', '!cairo_glyphs.vertical(0)')
    change('''    std::vector<int>::const_iterator aEnd = glyph_extrarotation.end();
    std::vector<int>::const_iterator aStart = glyph_extrarotation.begin();
    std::vector<int>::const_iterator aI = aStart;
    while (aI != aEnd)
    {
        int nGlyphRotation = *aI;

        std::vector<int>::const_iterator aNext = nGlyphRotation?(aI+1):std::find_if(aI+1, aEnd, hasRotation);

        size_t nStartIndex = std::distance(aStart, aI);
        size_t nLen = std::distance(aI, aNext);''',
           '''    size_t nStartIndex = 0;
    while (nStartIndex < nGlyphs)
    {
        int nGlyphRotation = cairo_glyphs.vertical(nStartIndex);
        const size_t next251 = cairo_glyphs.endOfRun(nStartIndex);
        size_t nLen = next251 - nStartIndex;''')
    change('        aI = aNext;', '        nStartIndex = next251;')
    # Each insertion transfers one Cairo reference to the cache. Vector
    # destruction, failed allocation, clear and eviction all release it.
    change('private:\n#if defined __cpp_lib_memory_resource',
           '''private:
    struct Release251 {
        void operator()(cairo_font_face_t* face) const noexcept {
            cairo_font_face_destroy(face);
        }
    };
    using Face251 = std::unique_ptr<cairo_font_face_t, Release251>;
#if defined __cpp_lib_memory_resource''')
    for kind in ('std::pmr::vector', 'std::vector'):
        change(kind + '< std::pair<cairo_font_face_t*, CacheId> > LRUFonts;',
               kind + '< std::pair<Face251, CacheId> > LRUFonts;')
    change('maLRUFonts.push_back( std::pair<cairo_font_face_t*, CairoFontsCache::CacheId>(pFont, rId) );',
           'maLRUFonts.emplace_back(Face251(pFont), rId);')
    change('        cairo_font_face_destroy(maLRUFonts.front().first);\n', '')
    change('return aI->first;', 'return aI->first.get();')
    return text


if __name__ == '__main__':
    path = Path(sys.argv[1])
    path.write_text(transform(path.read_text()))
