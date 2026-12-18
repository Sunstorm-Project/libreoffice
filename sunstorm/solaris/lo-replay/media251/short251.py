from pathlib import Path
s=Path('/src/vcl/source/gdi/CommonSalLayout.cxx').read_text()
s='#include "short251.hxx"\n'+s
i=s.index('            hb_buffer_add_utf16(\n                pHbBuffer,')
j=s.index('            // Populate glyph cluster',i)
old=s[i:j]
shapers=next(line for line in old.splitlines() if 'const char*const pHbShapers' in line)
old=old.replace(shapers+'\n','')
s=s[:i]+shapers+'''
            short251::Result cached;
            static const bool reuse = std::getenv("SST251_SHORT_SHAPE") != nullptr;
            bool served = reuse && nMinRunPos==0 && nEndRunPos==nLength &&
                maFeatures.empty() && !isGraphite &&
                short251::shape(pHbFont, pHbBuffer, pHbShapers,
                                reinterpret_cast<const uint16_t*>(pStr), nRunLen, cached);
            if (!served)
            {
'''+''.join('    '+s1+'\n' if s1 else '\n' for s1 in old.rstrip().splitlines())+'''
            }
'''+s[j:]
for source,target in [('int nRunGlyphCount = hb_buffer_get_length(pHbBuffer);','int nRunGlyphCount = served && cached.count ? cached.count : hb_buffer_get_length(pHbBuffer);'),('*pHbGlyphInfos = hb_buffer_get_glyph_infos(pHbBuffer, nullptr);','*pHbGlyphInfos = served && cached.count ? cached.info : hb_buffer_get_glyph_infos(pHbBuffer, nullptr);'),('*pHbPositions = hb_buffer_get_glyph_positions(pHbBuffer, nullptr);','*pHbPositions = served && cached.count ? cached.positions : hb_buffer_get_glyph_positions(pHbBuffer, nullptr);')]:
    assert s.count(source)==1
    s=s.replace(source,target)
Path('CommonSalLayout.cxx').write_text(s)
