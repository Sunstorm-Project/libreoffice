"""Bound initial shaping storage by the subrun and the requested draw range."""
from pathlib import Path
import sys


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)


def transform(s):
    s = once(s, '#include <map>', '#include <algorithm>\n#include <map>')
    start = s.index('struct UnclusteredGlyphData')
    end = s.index('// This is a helper class', start)
    s = s[:start]+'''struct UnclusteredGlyphData
{
    sal_Int32 m_nGlyphId;
    sal_Int32 m_nCluster;
    bool m_bUsed = false;

    bool operator<(const UnclusteredGlyphData& other) const
    {
        return m_nGlyphId < other.m_nGlyphId ||
            (m_nGlyphId == other.m_nGlyphId && m_nCluster < other.m_nCluster);
    }
};

// Reserve only storage for likely output. A cluster can still expand, so
// the estimate must never restrict how many glyphs are emitted.
size_t initialGlyphCount251(int first, int last, int drawFirst, int drawLast,
                            int runFirst, int runLast, int glyphs)
{
    int lo = std::max(first, drawFirst);
    int hi = std::min(last, drawLast);
    if (hi <= lo)
        return 0;
    if (runFirst == first && runLast == last && lo == first && hi == last)
        return glyphs;
    return hi - lo;
}

template<class Runs> size_t scriptIndex251(const Runs& runs, int pos)
{
    // ScriptRun yields ordered, disjoint half-open intervals.
    auto it = std::lower_bound(runs.begin(), runs.end(), pos,
        [](const auto& run, int p) { return run.nEnd <= p; });
    return it != runs.end() && it->nStart <= pos ? it - runs.begin() : runs.size();
}

'''+s[end:]
    s = once(s, 'std::multimap<sal_Int32, UnclusteredGlyphData> m_aGlyphs;',
             'std::vector<UnclusteredGlyphData> m_aGlyphs;')
    s = once(s, 'UnclusteredGlyphMapper(bool bEnable, int nGlyphCapacity)',
             'explicit UnclusteredGlyphMapper(bool bEnable)')
    s = once(s, '        hb_buffer_pre_allocate(m_pHbBuffer, nGlyphCapacity);\n', '')
    start = s.index('        if (auto it = m_aGlyphs.lower_bound(nClusterId);')
    end = s.index('        return nClusterId;', start)
    s = s[:start]+'''        // The old cluster-ordered multimap picked the lowest unused
        // cluster >= nClusterId with this glyph ID. Ties are identical.
        auto it = std::lower_bound(m_aGlyphs.begin(), m_aGlyphs.end(),
                                   UnclusteredGlyphData{nGlyphId, nClusterId});
        for (; it != m_aGlyphs.end() && it->m_nGlyphId == nGlyphId; ++it)
        {
            if (!it->m_bUsed)
            {
                it->m_bUsed = true;
                return it->m_nCluster;
            }
        }
'''+s[end:]
    s = once(s, 'rElement.second.m_bUsed = false;', 'rElement.m_bUsed = false;')
    s = once(s, '''        int nRunGlyphCount = hb_buffer_get_length(m_pHbBuffer);''',
             '''        int nRunGlyphCount = hb_buffer_get_length(m_pHbBuffer);
        m_aGlyphs.reserve(nRunGlyphCount);''')
    s = once(s, '''            m_aGlyphs.emplace(nCharPos, UnclusteredGlyphData{ nGlyphIndex });
        }''', '''            m_aGlyphs.push_back({ nGlyphIndex, nCharPos });
        }
        std::sort(m_aGlyphs.begin(), m_aGlyphs.end());''')
    s = once(s, '''    int nGlyphCapacity = 2 * (rArgs.mnEndCharPos - rArgs.mnMinCharPos);
    m_GlyphItems.reserve(nGlyphCapacity);
''', '')
    s = once(s, '''    UnclusteredGlyphMapper stClusterMapper{
        bool{ rArgs.mnFlags & SalLayoutFlags::UnclusteredGlyphs }, nGlyphCapacity
    };''', '''    const bool remap = bool{ rArgs.mnFlags & SalLayoutFlags::UnclusteredGlyphs };
    UnclusteredGlyphMapper stClusterMapper{remap};''')
    s = once(s, '    hb_buffer_pre_allocate(pHbBuffer, nGlyphCapacity);',
             '    std::vector<SubRun> aSubRuns;')
    for indent, buf in [('        ', 'm_pHbBuffer'), ('            ', 'pHbBuffer')]:
        token = '\n'+indent+'hb_buffer_add_utf16('
        s = once(s, token, '\n'+indent+'hb_buffer_pre_allocate('+buf+', nRunLen);'+token)
    s = once(s, '''        std::vector<SubRun> aSubRuns;
        int nCurrentPos = nBidiMinRunPos;
        size_t k = 0;
        for (; k < pTextLayout->runs.size(); ++k)
        {
            vcl::text::Run const& rRun(pTextLayout->runs[k]);
            if (rRun.nStart <= nCurrentPos && nCurrentPos < rRun.nEnd)
            {
                break;
            }
        }''', '''        aSubRuns.clear();
        int nCurrentPos = nBidiMinRunPos;
        size_t k = scriptIndex251(pTextLayout->runs, nCurrentPos);''')
    s = once(s, '''            int nRunGlyphCount = hb_buffer_get_length(pHbBuffer);''',
             '''            int nRunGlyphCount = hb_buffer_get_length(pHbBuffer);
            if (m_GlyphItems.empty() && nRunGlyphCount)
                m_GlyphItems.reserve(initialGlyphCount251(
                    rArgs.mnMinCharPos, rArgs.mnEndCharPos, rArgs.mnDrawMinCharPos,
                    rArgs.mnDrawEndCharPos, nMinRunPos, nEndRunPos, nRunGlyphCount));''')
    s = once(s, '''            bool bEndClusterOutOfOrder = false;
            {''', '''            bool bEndClusterOutOfOrder = false;
            // Without remapping the original and clustered positions coincide.
            // A wholly drawn run cannot straddle either clipping boundary.
            if (remap && (rArgs.mnDrawMinCharPos > nMinRunPos ||
                          rArgs.mnDrawEndCharPos < nEndRunPos))
            {''')
    return once(s, '                auto nOrigCharPos = stClusterMapper.RemapGlyph(nCharPos, nGlyphIndex);',
                '                auto nOrigCharPos = remap ? stClusterMapper.RemapGlyph(nCharPos, nGlyphIndex) : nCharPos;')


def share(s):
    """Finish after script-runs has hoisted the language and subrun list."""
    # The mapper copies only glyph IDs and character positions. Produce
    # them first, then reuse that buffer for the grapheme-level result.
    begin = s.index('        if (!m_bEnable)',s.index('explicit UnclusteredGlyphMapper'))
    end = s.index('    [[nodiscard]] sal_Int32 RemapGlyph',begin)
    s = s[:begin]+"""    }

    UnclusteredGlyphMapper(const UnclusteredGlyphMapper&) = delete;
    UnclusteredGlyphMapper& operator=(const UnclusteredGlyphMapper&) = delete;

    ~UnclusteredGlyphMapper()
    {
        if (m_pHbBuffer)
            hb_buffer_destroy(m_pHbBuffer);
    }

"""+s[end:]
    begin = s.index('    void ShapeSubRun(')
    body = s.index('        hb_buffer_clear_contents(m_pHbBuffer);',begin)
    copied = s.index('        int nRunGlyphCount = hb_buffer_get_length(m_pHbBuffer);',body)
    params = s[s.index('(',begin)+1:s.index(')\n',begin)]
    calls = s[body:copied].rstrip()
    calls = once(calls, '        hb_buffer_set_cluster_level(m_pHbBuffer, HB_BUFFER_CLUSTER_LEVEL_CHARACTERS);',
                 """        if (m_bEnable)
            hb_buffer_set_cluster_level(m_pHbBuffer, characters
                ? HB_BUFFER_CLUSTER_LEVEL_CHARACTERS : HB_BUFFER_CLUSTER_LEVEL_DEFAULT);""")
    calls = once(calls, '        hb_buffer_set_flags(m_pHbBuffer,', """#if HB_VERSION_ATLEAST(4, 0, 0)
        if (!characters)
            nHbFlags |= HB_BUFFER_FLAG_PRODUCE_UNSAFE_TO_CONCAT;
#endif
        hb_buffer_set_flags(m_pHbBuffer,""")
    s = s[:begin]+"""    // The map owns its data. Only the final pass exposes buffer
    // pointers, which remain valid until the next subrun.
    hb_buffer_t* ShapeSubRun("""+params+""")
    {
        if (!m_pHbBuffer)
            m_pHbBuffer = hb_buffer_create();
        if (m_bEnable)
        {
            Shape(pStr, nLength, aSubRun, pHbFont, maFeatures, oHbLanguage, true);
            Collect();
        }
        Shape(pStr, nLength, aSubRun, pHbFont, maFeatures, oHbLanguage, false);
        return m_pHbBuffer;
    }

private:
    void Shape("""+params+""", bool characters)
    {
"""+calls+"""
    }

    void Collect()
    {
        m_aGlyphs.clear();
"""+s[copied:]
    s = once(s, '    hb_buffer_t* pHbBuffer = hb_buffer_create();\n', '')
    # Release both the buffer and the remapping vector before invoking
    # fallback services, including in the single-pass case.
    marker = '    UnclusteredGlyphMapper stClusterMapper{remap};'
    s = once(s, marker, '    { // Shaping scratch belongs to this layout only.\n'+marker)
    s = once(s, '    hb_buffer_destroy(pHbBuffer);\n\n', '    }\n\n')
    first = s.index('            hb_buffer_clear_contents(pHbBuffer);')
    language = s.index('            if (!languageReady)',first)
    last = s.index('            hb_buffer_set_language(pHbBuffer,',language)
    count = s.index('            int nRunGlyphCount = hb_buffer_get_length(pHbBuffer);',last)
    # New HarfBuzz settings or changes to the order of shapers must be
    # reviewed before deleting the former independent grapheme pass.
    import hashlib
    if hashlib.sha256((s[first:language]+s[last:count]).encode()).hexdigest() != 'b42599d61d009aad37f4f0441b7eef0a512509491ffdf25bbc481b7573182580':
        raise ValueError('review grapheme shaping inputs')
    return s[:first]+"""            const int nMinRunPos = aSubRun.mnMin;
            const int nEndRunPos = aSubRun.mnEnd;
"""+s[language:last]+"""            auto* pHbBuffer = stClusterMapper.ShapeSubRun(
                pStr, nLength, aSubRun, pHbFont, maFeatures, oHbLanguage);

"""+s[count:]


if __name__ == '__main__':
    src = Path(sys.argv[1])/'vcl/source/gdi/CommonSalLayout.cxx'
    Path('CommonSalLayout.cxx').write_text(transform(src.read_text()))
