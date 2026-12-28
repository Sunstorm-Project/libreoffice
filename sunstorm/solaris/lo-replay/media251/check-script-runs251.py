# SPDX-License-Identifier: MPL-2.0
"""Compare both overlay versions with the real ScriptRun and size-aware LRU."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shlex
import subprocess
import sys

prelude = r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <deque>
#include <memory>
#include <span>
#include <string>
#include <vector>
#include <unicode/uchar.h>
#include <unicode/ubidi.h>
#include <unicode/uobject.h>
#include <unicode/uscript.h>
#include <hb-icu.h>
#include <o3tl/lru_map.hxx>
#define UNLESS_MERGELIBS(x)
namespace rtl {
bool isHighSurrogate(int c) { return U16_IS_LEAD(c); }
bool isLowSurrogate(int c) { return U16_IS_TRAIL(c); }
int combineSurrogates(int h,int l) { return U16_GET_SUPPLEMENTARY(h,l); }
}
using sal_Unicode = char16_t;
using sal_Int32 = int32_t;
using sal_UCS4 = uint32_t;
struct OUString : std::u16string_view {
    using std::u16string_view::basic_string_view;
    const char16_t* getStr() const { return data(); }
    int getLength() const { return size(); }
    sal_UCS4 iterateCodePoints(int* pos, int step) const {
        assert(step==0);
        int copy=*pos;
        return iterateCodePoints(&copy);
    }
    sal_UCS4 iterateCodePoints(int* pos) const {
        UChar32 c;
        U16_NEXT(data(), *pos, getLength(), c);
        return c;
    }
};
struct FirstCharsStringHash {
    size_t operator()(OUString s) const { return std::hash<std::u16string_view>{}(s.substr(0,100)); }
};
using FastStringCompareEqual = std::equal_to<OUString>;
struct Run {
    int nStart,nEnd;
    UScriptCode nCode;
    bool operator==(const Run&) const = default;
};
unsigned built, fullRuns;
'''

exercise = r'''
struct OString : std::string {
    using std::string::basic_string;
    bool isEmpty() const {return empty();}
    int getLength() const {return size();}
    const char* getStr() const {return data();}
};
int languageLookups=0;
hb_language_t resolve(const char* code,int n) {
    ++languageLookups;
    return hb_language_from_string(code,n);
}
void languages() {
    for (OString overrideName : {"", "zh-Hant-TW", "en-US"})
        for (OString base : {"", "ar", "ja-JP", "de-DE"})
            for (int n : {0,1,17}) {
                const auto& msLanguage = overrideName;
                int calls = languageLookups;
                const auto& expected = msLanguage.empty() ? base : msLanguage;
                auto tag = hb_language_from_string(expected.data(),expected.size());
                auto* pHbBuffer = hb_buffer_create();
                // SETUP
                for (int i=0;i<n;++i) {
                    hb_buffer_clear_contents(pHbBuffer);
                    // LANGUAGE
                    assert(hb_buffer_get_language(pHbBuffer)==tag);
                }
                hb_buffer_destroy(pHbBuffer);
                assert(languageLookups-calls == (UPDATED ? int(n!=0) : n));
            }
    std::fprintf(stderr,"language resolutions %d\n",languageLookups);
}
struct Args { OUString mrStr; int mnFlags; int maLanguageTag = 0; };
enum SalLayoutFlags { Vertical = 1 };
int GetVerticalOrientation(int c,int) { return u_getIntPropertyValue(c,UCHAR_VERTICAL_ORIENTATION); }
bool HasVerticalAlternate(int c,int v) { return (c+v)%2 == 0; }
using LogicalFontInstance = struct Font { int m_nCount; };
struct Glyph { LogicalFontInstance* m_pFont; };
using FontInstanceList = o3tl::lru_map<int,std::shared_ptr<Font>>;
struct GlyphBoundRectCache {
    using key_value_pair_t = std::pair<Glyph,int>;
    std::vector<key_value_pair_t> glyphs;
    template<class Fn> void remove_if(Fn fn) { std::erase_if(glyphs, fn); }
};
struct Fonts {
    FontInstanceList maFontInstanceList{100};
    GlyphBoundRectCache m_aBoundRectCache;
    LogicalFontInstance* mpLastHitCacheEntry = nullptr;
    void evict() {
        static const size_t FONTCACHE_MAX = 24;
        // EVICT
    }
};
void eviction() {
    for (int n=20;n<=36;++n) for (int mask=0;mask<256;++mask) {
        Fonts f;
        for (int i=0;i<n;++i) {
            auto font=std::make_shared<Font>(1+((mask>>(i%8))&1));
            if (i==mask%n) f.mpLastHitCacheEntry=font.get();
            f.maFontInstanceList.insert({i,font});
            for (int j=0;j<3;++j)
                f.m_aBoundRectCache.glyphs.push_back({{font.get()},i*3+j});
        }
        f.evict();
        std::printf("last %d ",bool(f.mpLastHitCacheEntry));
        for (auto& it:f.maFontInstanceList) std::printf("%d ",it.first);
        for (auto& it:f.m_aBoundRectCache.glyphs) std::printf("%d ",it.second);
        std::puts("");
    }
}
std::vector<Run> upstreamRuns(const char16_t* p, int length) {
    std::vector<Run> result;
    vcl::ScriptRun r(reinterpret_cast<const UChar*>(p),length);
    while (r.next())
        result.emplace_back(r.getScriptStart(),r.getScriptEnd(),r.getScriptCode());
    return result;
}
int main() {
    using namespace vcl::text;
    // SINGLE_RUN_CHECK
    std::deque<std::u16string> samples;
    for (int i=0;i<128;++i) for (int j=0;j<128;++j)
        samples.push_back({char16_t(i),char16_t(j)});
    for (int i=0;i<=70;++i) for (char16_t c:u"Az5(-") {
        samples.emplace_back(i,c);
        samples.emplace_back(i,c);
        if(i) samples.back()[i/2]=u'\u0301';
    }
    for (auto s:{u"Hello (world)",u"123.4",u"123: ABC",u"آب(a)ب",u"日本語abc",
                 u"עִבְרִית",u"😀a😀",u"क्‍ष",u"日\uFE00ab",u"🍎",u"🍏",u"😃"})
        samples.emplace_back(s);
    samples.emplace_back(4096,u' ');
    samples.back().back() = u'漢';
    samples.emplace_back(4096,u' ');
    samples.back().back() = u'X';
    CacheProbe cache;
    size_t cases=0, vectors=0;
    for (auto& s:samples) {
        OUString text(s.data(),s.size());
        auto item=cache.Create(text);
        auto n=built;
        auto reference=upstreamRuns(text.getStr(),text.getLength());
        built=n;
        assert(reference==item->runs);
        assert(cache.Create(text)==item);
        if (s.empty() || s.size()>70) continue;
        for (bool isGraphite:{false,true}) for (bool bRightToLeft:{false,true})
            for (int vertical:{0,1}) {
                auto pTextLayout=item.get();
                Args rArgs{text,vertical};
                int nBidiMinRunPos=0,nBidiEndRunPos=text.getLength();
                std::vector<SubRun> aSubRuns;
                ++cases;
                // DIVIDE
                std::printf("%d %d %d %d\n",aSubRun.mnMin,aSubRun.mnEnd,
                            int(aSubRun.maScript),int(aSubRun.maDirection));
                }
                vectors += aSubRuns.capacity()!=0;
            }
    }
    std::fprintf(stderr,"%zu texts, %u analyses, %zu divisions, %zu with vector storage\n",
                 samples.size(),built,cases,vectors);
    cache.cache.clear();
    auto start=built;
    for(int pass=0;pass<2;++pass) for(int i=10000;i<14096;++i) {
        auto digits=std::to_string(i);
        samples.emplace_back(digits.begin(),digits.end());
        cache.Create(OUString(samples.back().data(),5));
    }
    std::fprintf(stderr,"8192 numeric requests, %u analyses, %zu retained, %zu charged bytes\n",
                 built-start,cache.cache.size(),cache.cache.total_size());
    assert(cache.cache.total_size()<=24576);
    // NUMERIC
    cache.cache.clear();
    start=built;
    fullRuns=0;
    unsigned count=0;
    uint32_t length;
    while (std::fread(&length,sizeof(length),1,stdin)) {
        samples.emplace_back(length,0);
        auto& label = samples.back();
        assert(std::fread(label.data(),sizeof(char16_t),length,stdin)==length);
        // LABEL_PROPERTIES
        auto item=cache.Create(OUString(label.data(),length));
        auto n=built;
        auto reference=upstreamRuns(label.data(),length);
        built=n;
        assert(reference==item->runs);
        ++count;
    }
    assert(count && std::feof(stdin) && cache.cache.total_size()<=24576);
    std::fprintf(stderr,"%u command labels, %u analyses, %zu retained, %zu charged bytes\n",
                 count,built-start,cache.cache.size(),cache.cache.total_size());
    std::fprintf(stderr,"%u full script scans for command labels\n",fullRuns);
    languages();
    eviction();
}
'''


def segment(text, first, end):
    start = text.index(first)
    return text[start:text.index(end,start)]


def probe(src, root, direct_runs):
    header = (src/'vcl/inc/scrptrun.h').read_text()
    icu = (src/'vcl/source/gdi/scrptrun.cxx').read_text()
    runs = (root/'TextLayoutCache.cxx').read_text()
    layout = (root/'CommonSalLayout.cxx').read_text()
    fonts = (root/'fontcache.cxx').read_text()
    updated = 'struct ScriptKey251' in runs
    if direct_runs != ('static int singleRun251' in runs) or direct_runs != ('static hb_script_t scriptTag251' in layout):
        raise ValueError('incomplete script overlay')
    code = prelude + header[header.index('namespace vcl'):]+icu[icu.index('namespace {'):]
    code += '\nnamespace vcl::text {\n'
    code += 'struct TextLayoutCache { std::vector<Run> runs; TextLayoutCache(const char16_t*,int); };\n'
    if direct_runs:
        code += segment(runs,'static int singleRun251','TextLayoutCache::TextLayoutCache')
    code += 'TextLayoutCache::TextLayoutCache(const char16_t* pStr,int nEnd) { ++built;\n'
    start = '    if (int simple = singleRun251' if direct_runs else '    vcl::ScriptRun aScriptRun'
    code += segment(runs,start,'struct TextLayoutCacheMap').replace(
        '    vcl::ScriptRun aScriptRun','    ++fullRuns; vcl::ScriptRun aScriptRun')
    code += 'struct CacheProbe {\n'+segment(runs,'    typedef o3tl::lru_map','    TextLayoutCacheMap(')
    code += 'CacheProbe():allocator(std::pmr::get_default_resource()),cache(24576) {}\n'
    code += segment(runs,'    std::shared_ptr<const TextLayoutCache> Create','    virtual OUString')
    code += '}; } }\n'
    if direct_runs:
        def direction(path):
            return segment(path.read_text(),'static UBiDiDirection getBiDiDirection',
                           'static SalLayoutGlyphs makeGlyphsSubset')
        code += r'''
namespace o3tl {
UChar32 iterateCodePoints(std::u16string_view text, int* index) {
    UChar32 c;
    U16_NEXT(text.data(), *index, int(text.size()), c);
    return c;
}
}
'''
        code += direction(src/'vcl/source/gdi/impglyphitem.cxx').replace(
            'getBiDiDirection(', 'upstreamDirection(')
        code += direction(root/'impglyphitem.cxx')
        code += segment(layout,'static bool spacing251','struct SubRun')
    code += segment(layout,'struct SubRun','struct UnclusteredGlyphData')
    code += segment(layout,'template<class Runs> size_t scriptIndex251','// This is a helper class')
    shared = 'auto* pHbBuffer = stClusterMapper.ShapeSubRun(' in layout
    division = segment(layout,'        // Find script subruns.',
                       '            const int nMinRunPos = aSubRun.' if shared else
                       '            hb_buffer_clear_contents')
    evict = segment(fonts,'        if (maFontInstanceList.size() >= FONTCACHE_MAX)','        assert(pFontInstance);')
    check = 'assert(built-start == 1 && cache.cache.size()==1);' if updated else 'assert(built-start==8192);'
    language = segment(layout, '            if (!languageReady)' if updated else
                       '            hb_language_t oHbLanguage = nullptr;',
                       '            auto* pHbBuffer = stClusterMapper.' if shared else
                       '            hb_buffer_set_flags')
    if shared:
        language += '            hb_buffer_set_language(pHbBuffer, oHbLanguage);'
    language = language.replace('hb_language_from_string(', 'resolve(').replace(
        'OUStringToOString(rArgs.maLanguageTag.getBcp47(), RTL_TEXTENCODING_ASCII_US)', 'base')
    setup = segment(layout,'    hb_language_t oHbLanguage = nullptr;','    const vcl::font::FontSelectPattern& rFontSelData') if updated else ''
    direct = r'''
    for (int c=0;c<=0x10ffff;++c) {
        char16_t s[5]={u'X',0,0,0,0};
        int n=1;
        U16_APPEND_UNSAFE(s,n,c);
        s[n++]=0x05d0;
        OUString text(s,n);
        assert(spacing251(text,1)==bool(u_isUWhiteSpace(c)));
        assert(privateUse251(c)==(u_charType(c)==U_PRIVATE_USE_CHAR));
        for (int i=0;i<=1;++i)
            for (int j=n-1;j<=n;++j)
                assert(getBiDiDirection(text,i,j-i)==upstreamDirection(text,i,j-i));
    }
    for (int i=0;i<USCRIPT_CODE_LIMIT;++i)
        assert(scriptTag251(UScriptCode(i))==hb_icu_script_to_script(UScriptCode(i)));
    std::vector<char16_t> accepted;
    for (int c=0;c<=65535;++c) {
        char16_t s[]={u'(',char16_t(c),u')',u'X'};
        if (!singleRun251(s+1,1)) continue;
        accepted.push_back(s[1]);
        for (int len:{1,3,4}) {
            auto* p=len==1?s+1:s;
            auto n=fullRuns;
            TextLayoutCache item(p,len);
            assert(n==fullRuns && item.runs==upstreamRuns(p,len));
        }
    }
    assert(accepted.size()==384+112+24+1);
    CacheProbe pairs;
    for(auto left:accepted) for(auto right:accepted) {
        char16_t s[]={left,right};
        auto text=pairs.Create(OUString(s,2));
        assert(text->runs==upstreamRuns(s,2));
    }
    assert(pairs.cache.size()==2 && fullRuns==0);
    std::fprintf(stderr,"%zu single-script pairs verified\n",accepted.size()*accepted.size());
    {
        CacheProbe bounded;
        auto label=bounded.Create(OUString(u"Menu",4));
        auto held=bounded.cache.total_size();
        std::u16string longText(16384,u'A');
        auto result=bounded.Create(OUString(longText.data(),longText.size()));
        assert(result->runs.size()==1 && result.use_count()==1);
        assert(bounded.cache.total_size()==held && bounded.Create(OUString(u"Menu",4))==label);
        std::u16string many;
        for(int i=0;i<2000;++i) many+=u"x漢";
        result=bounded.Create(OUString(many.data(),many.size()));
        assert(result->runs.size()==4000 && result.use_count()==1);
        assert(bounded.cache.total_size()==held && bounded.Create(OUString(u"Menu",4))==label);
    }
    assert(fullRuns==1);
    built=fullRuns=0;
''' if direct_runs else ''
    properties = r"""
        assert(getBiDiDirection(label,0,length)==upstreamDirection(label,0,length));
        OUString text(label.data(),length);
        for(int i=0;i<text.getLength();++i) {
            int pos=i;
            assert(spacing251(text,i)==bool(u_isUWhiteSpace(text.iterateCodePoints(&pos))));
        }
    """ if direct_runs else ''
    return code+(exercise.replace('// LABEL_PROPERTIES',properties).replace('// SINGLE_RUN_CHECK',direct).replace('// DIVIDE',division).replace('// EVICT',evict)
                 .replace('// NUMERIC',check).replace('// SETUP',setup)
                 .replace('// LANGUAGE',language).replace('UPDATED',str(int(updated))))


def labels(registry):
    import struct
    import xml.etree.ElementTree as ET
    name = '{http://openoffice.org/2001/registry}name'
    out = bytearray()
    for module in ('GenericCommands','WriterCommands','CalcCommands','DrawImpressCommands'):
        root = ET.parse(registry/(module+'.lazy')).getroot()
        if root.attrib[name] != module:
            raise ValueError(module)
        for prop in root.iter('prop'):
            if prop.attrib[name] not in ('Label','ContextLabel','PopupLabel','TooltipLabel'):
                continue
            text = prop.findtext('value')
            if text:
                raw = text.encode('utf-16-le' if sys.byteorder == 'little' else 'utf-16-be')
                out.extend(struct.pack('=I',len(raw)//2))
                out.extend(raw)
    return out


def main(src, baseline, candidate, registry):
    corpus = labels(registry)
    flags = shlex.split(subprocess.check_output(
        ['pkg-config','--cflags','--libs','harfbuzz-icu','icu-uc'],text=True))
    with TemporaryDirectory() as tmp:
        results = []
        for direct_runs,root in enumerate((baseline,candidate)):
            source = Path(tmp)/'check.cxx'
            source.write_text(probe(src,root,direct_runs))
            exe = Path(tmp)/'probe'
            subprocess.run(['g++','-std=c++20','-O2','-Wall','-Wextra','-Werror',
                            '-I'+str(root/'include'),source,*flags,'-o',exe],check=True)
            results.append(subprocess.check_output([exe],input=corpus))
        if not results[0] or results[0] != results[1]:
            raise ValueError('different run or eviction decisions')
        print('Script runs, subrun boundaries and font eviction agree')


def compare(previous, current, *, raw=False):
    import runpy
    stage = runpy.run_path(str(Path(__file__).with_name('resident-stage251.py')))
    paths = ['inputs/desktop/control','inputs/desktop/trial']
    if not raw:
        paths += ['newplain/tree/libreoffice/program','install/tree/libreoffice/program']
    for sub in paths:
        a,b = [stage['Executable']((p/sub/'soffice.bin').read_bytes()) for p in (previous,current)]
        stage['script_transition'](a,b)
        from copy import copy
        for name,*_ in stage['script_contract']():
            bad = copy(a)
            bad.names = list(a.names)
            bad.names[bad.names.index(name)] = b'unreviewed'
            try:
                stage['script_transition'](bad,b)
            except ValueError:
                continue
            raise AssertionError('accepted unreviewed migration')
        for bad in (a,b):
            try:
                stage['script_transition'](bad,bad)
            except ValueError:
                continue
            raise AssertionError('accepted absent migration')
        print(sub,len(a.sy),len(b.sy))
        if sub.endswith('/program'):
            for p in (previous,current):
                libs = [lib for lib in (p/sub).glob('*.so*') if lib.is_file()]
                if not libs:
                    raise ValueError('no clients')
                for lib in libs:
                    image = stage['Image'](lib)
                    if stage['script_list'] in image.refs | image.weak_refs | image.defs:
                        raise ValueError('script list dependency '+lib.name)
                print(len(libs),'libraries checked')


if __name__ == '__main__':
    cmd,*args = sys.argv[1:]
    if cmd in ('raw','packages'):
        compare(*map(Path,args),raw=cmd=='raw')
    elif cmd == 'native':
        main(*map(Path,args))
    else:
        raise ValueError(cmd)
