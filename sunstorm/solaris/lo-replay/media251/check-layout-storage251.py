"""Compare the original and generated cluster algorithms with native HarfBuzz."""
from pathlib import Path
import argparse
import shlex
import subprocess
import tempfile

prelude = r'''
#include <algorithm>
#include <cassert>
#include <climits>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <map>
#include <new>
#include <string>
#include <vector>
#include <hb-ot.h>
#define SAL_WARN(...)
using sal_Unicode=char16_t;
using sal_Int32=int32_t;
size_t allocations, bytes, emitted, cases, retained, requested;
size_t liveBuffers, peakBuffers, creates;
hb_buffer_t* createProbe() {
    ++creates;
    peakBuffers=std::max(peakBuffers,++liveBuffers);
    return hb_buffer_create();
}
void destroyProbe(hb_buffer_t* p) {
    assert(liveBuffers);
    --liveBuffers;
    hb_buffer_destroy(p);
}
#define hb_buffer_create createProbe
#define hb_buffer_destroy destroyProbe
bool counting;
void* operator new(size_t n) {
    if (counting) { ++allocations; bytes+=n; }
    if (auto p=std::malloc(n?n:1)) return p;
    throw std::bad_alloc();
}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete(void* p,size_t) noexcept {std::free(p);}
'''
exercise = r'''
void compare(hb_font_t* font, const std::u16string& text, hb_script_t script,
             hb_direction_t direction, int lo, int hi, bool remap) {
    int len=text.size();
    bool bRightToLeft=direction==HB_DIRECTION_RTL;
    SubRun aSubRun{0,len,script,direction};
    int nMinRunPos=0,nEndRunPos=len;
    struct { int mnDrawMinCharPos, mnDrawEndCharPos; } rArgs{lo,hi};
    auto lang=hb_language_from_string("und",-1);
#if SHARED
    UnclusteredGlyphMapper stClusterMapper{remap};
    assert(!liveBuffers);
    // Reuse a buffer previously shaped with a different direction,
    // text span and language. No state may escape into the next run.
    SubRun prior{0,1,HB_SCRIPT_LATIN,HB_DIRECTION_RTL};
    auto* previous=stClusterMapper.ShapeSubRun(u"x!",2,prior,font,{},hb_language_from_string("de",-1));
    counting=true;
    auto* buf=stClusterMapper.ShapeSubRun(text.data(),len,aSubRun,font,{},lang);
    counting=false;
    assert(previous==buf && hb_buffer_get_cluster_level(buf)==HB_BUFFER_CLUSTER_LEVEL_DEFAULT);
    assert(hb_buffer_get_direction(buf)==direction && hb_buffer_get_language(buf)==lang);
#else
    auto buf=hb_buffer_create();
#if UPDATED
    UnclusteredGlyphMapper stClusterMapper{remap};
    hb_buffer_pre_allocate(buf,len);
#else
    UnclusteredGlyphMapper stClusterMapper{remap,2*len};
    hb_buffer_pre_allocate(buf,2*len);
#endif
    hb_buffer_set_direction(buf,direction);
    hb_buffer_set_script(buf,script);
    hb_buffer_set_language(buf,lang);
    hb_buffer_set_flags(buf,hb_buffer_flags_t(HB_BUFFER_FLAG_BOT|HB_BUFFER_FLAG_EOT|
        HB_BUFFER_FLAG_PRODUCE_SAFE_TO_INSERT_TATWEEL|HB_BUFFER_FLAG_PRODUCE_UNSAFE_TO_CONCAT));
    hb_buffer_add_utf16(buf,reinterpret_cast<const uint16_t*>(text.data()),len,0,len);
    hb_shape(font,buf,nullptr,0);
    counting=true;
    stClusterMapper.ShapeSubRun(text.data(),len,aSubRun,font,{},lang);
    counting=false;
#endif
    int nRunGlyphCount=hb_buffer_get_length(buf);
    auto pHbGlyphInfos=hb_buffer_get_glyph_infos(buf,nullptr);
    auto pHbPositions=hb_buffer_get_glyph_positions(buf,nullptr);
    // PREPASS
    std::vector<int> slots;
#if UPDATED
    slots.reserve(initialGlyphCount251(0,len,lo,hi,0,len,nRunGlyphCount));
#else
    slots.reserve(2*len);
#endif
    requested+=slots.capacity();
    std::cout << lo << ',' << hi << ',' << nRunGlyphCount << ':';
    for (int i=0;i<nRunGlyphCount;++i) {
        int nGlyphIndex=pHbGlyphInfos[i].codepoint;
        int nCharPos=pHbGlyphInfos[i].cluster;
        // REMAP
        int lower=bStartClusterOutOfOrder?nCharPos:nOrigCharPos;
        int upper=bEndClusterOutOfOrder?nCharPos:nOrigCharPos;
        bool draw=lower>=lo && upper<hi;
        if (draw) slots.push_back(nGlyphIndex);
        auto pos=pHbPositions[i];
        std::cout << nGlyphIndex << ',' << nCharPos << ',' << nOrigCharPos << ','
          << pos.x_advance << ',' << pos.y_advance << ',' << pos.x_offset << ','
          << pos.y_offset << ',' << hb_glyph_info_get_glyph_flags(pHbGlyphInfos+i) << ',' << draw << ';';
    }
    std::cout << '\n';
    emitted+=slots.size();
    retained+=slots.capacity();
    ++cases;
#if !SHARED
    hb_buffer_destroy(buf);
#endif
}
int main(int argc, char** argv) {
#if UPDATED
    struct Run {int nStart, nEnd;};
    std::vector<Run> runs;
    assert(scriptIndex251(runs,0)==0);
    for (int i=0;i<2048;++i) runs.push_back({3*i,3*i+2});
    for (int pos=-1;pos<=6144;++pos) {
        auto it=std::find_if(runs.begin(),runs.end(),[=](Run r){return r.nStart<=pos && pos<r.nEnd;});
        assert(scriptIndex251(runs,pos)==size_t(it-runs.begin()));
    }
    assert(initialGlyphCount251(0,4096,20,32,0,4096,4096)==12);
    assert(initialGlyphCount251(0,4096,INT_MIN,INT_MAX,0,4096,4100)==4100);
    assert(initialGlyphCount251(0,4096,INT_MIN,INT_MAX,0,200,200)==4096);
    assert(initialGlyphCount251(10,20,30,40,10,20,10)==0);
#endif
    for (int f=1;f<argc;++f) {
        auto b=hb_blob_create_from_file(argv[f]);
        auto face=hb_face_create(b,0);
        assert(hb_face_get_glyph_count(face));
        auto font=hb_font_create(face);
        hb_ot_font_set_funcs(font);
        for (std::u16string s : {u"office ffi",u"abcabc",u"a\u0301\u0308b\u0301",
                                 u"سَلَام",u"אבג\u05b0",u"日本語",u"😀a😀",u"क्‍ष"}) {
            auto script=hb_unicode_script(hb_unicode_funcs_get_default(),s.front());
            for (auto dir:{HB_DIRECTION_LTR,HB_DIRECTION_RTL,HB_DIRECTION_TTB})
                for (bool remap:{false,true}) {
                    compare(font,s,script,dir,INT_MIN,INT_MAX,remap);
                    for (int lo=0;lo<int(s.size());++lo)
                        for (int hi=lo+1;hi<=int(s.size());++hi)
                            compare(font,s,script,dir,lo,hi,remap);
                }
        }
        std::u16string paragraph;
        for (int i=0;i<256;++i) paragraph+=u"abc abc ";
        for (bool remap:{false,true}) {
            compare(font,paragraph,HB_SCRIPT_LATIN,HB_DIRECTION_LTR,120,132,remap);
            compare(font,paragraph,HB_SCRIPT_LATIN,HB_DIRECTION_LTR,0,paragraph.size(),remap);
        }
        hb_font_destroy(font);
        hb_face_destroy(face);
        hb_blob_destroy(b);
    }
    assert(!liveBuffers && peakBuffers==(SHARED ? 1 : 2));
    assert(creates==(SHARED ? cases : cases+cases/2));
    std::cerr << "buffer creates " << creates << " peak " << peakBuffers << " cases " << cases << " glyphs " << emitted << " mapper allocations "
              << allocations << " bytes " << bytes << " slots requested " << requested
              << " final " << retained << '\n';
}
'''


def probe(s):
    mapper = s[s.index('struct SubRun'):s.index('\n};\n}', s.index('class UnclusteredGlyphMapper'))+4]
    a = s.index('bool bStartClusterOutOfOrder = false;')
    b = s.index('stClusterMapper.Reset();', a)
    prepass = s[a:s.index('}', b)+1]
    line, = [line for line in s.splitlines() if 'auto nOrigCharPos =' in line and 'nCharPos,' in line]
    return prelude+mapper+exercise.replace('// PREPASS', prepass).replace('// REMAP', line)


parser = argparse.ArgumentParser()
parser.add_argument('--source', type=Path, default=Path('/src'))
parser.add_argument('--fonts', type=Path, default=Path('truetype'))
parser.add_argument('--dejavu', type=Path, default=Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
parser.add_argument('--shared', action='store_true')
args = parser.parse_args()
with tempfile.TemporaryDirectory() as tmp:
    fonts = sorted(args.fonts.glob('*.ttf'))
    assert len(fonts)==13
    fonts.append(args.dejavu)
    flags = shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','harfbuzz'],text=True))
    results = []
    for updated, root in enumerate((args.source/'vcl/source/gdi',Path.cwd())):
        exe = Path(tmp)/str(updated)
        text = (root/'CommonSalLayout.cxx').read_text()
        shared = 'auto* pHbBuffer = stClusterMapper.ShapeSubRun(' in text
        if updated:
            assert not args.shared or shared
            assert 'm_GlyphItems.reserve(initialGlyphCount251(' in text
            if shared:
                assert text.count('hb_buffer_create()')==text.count('hb_buffer_destroy(')==1
                assert 'auto* pHbBuffer = stClusterMapper.ShapeSubRun(' in text
                assert 'hb_buffer_pre_allocate(m_pHbBuffer, nRunLen);' in text
            else:
                assert 'hb_buffer_pre_allocate(pHbBuffer, nRunLen);' in text
        else:
            assert 'int nGlyphCapacity = 2 * (rArgs.mnEndCharPos - rArgs.mnMinCharPos);' in text
            assert 'm_GlyphItems.reserve(nGlyphCapacity);' in text
        src = probe(text)
        subprocess.run(['g++','-std=c++20','-O2',f'-DUPDATED={updated}',f'-DSHARED={int(shared)}','-x','c++','-',*flags,
                        '-o',exe],input=src,text=True,check=True)
        results.append(subprocess.check_output([exe,*fonts]))
    assert results[0] and results[0]==results[1]
    print('Glyphs, positions, remaps and draw decisions identical')
