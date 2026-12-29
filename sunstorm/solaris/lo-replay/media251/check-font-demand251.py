"""Compile the pinned font enumeration and glyph cache reset against counting stubs."""
from pathlib import Path
import runpy
import subprocess
import tempfile

here = Path(__file__).resolve().parent.parent
changes = runpy.run_path(str(here/'font-demand.py'))
budget = runpy.run_path(str(here/'cache-budget.py'))


def source(name):
    return subprocess.check_output(['git', 'show', 'HEAD:'+name], cwd=here, text=True)


support = r'''
#include <cassert>
#include <cstring>
#include <map>
#include <memory>
#include <set>
#include <optional>
#include <vector>
#include <algorithm>
using FcChar8 = unsigned char;
using fontID = int;
using OString = int;
int created, retained, released;
struct FcPattern { int id, reason; bool destroyed=false; };
struct FcFontSet {
    int nfont=0;
    FcPattern* fonts[320]{};
};
FcFontSet* FcFontSetCreate(){ ++created; return new FcFontSet; }
void FcFontSetDestroy(FcFontSet* set){delete set;}
void FcPatternDestroy(FcPattern* p){assert(p->reason && !p->destroyed); p->destroyed=true; ++released;}
void FcPatternReference(FcPattern*){ ++retained; }
void FcFontSetAdd(FcFontSet* set, FcPattern* f){set->fonts[set->nfont++]=f;}
enum { FC_FAMILY, FC_FILE };
void FcPatternGetString(FcPattern* f,int,int,FcChar8** out){
    static FcChar8 name[]="Other";
    *out=f->reason==1 ? name : nullptr;
}
bool isPreviouslyDuplicateOrObsoleted(FcFontSet* s,int i){for(int j=0;j<i;++j)assert(!s->fonts[j]->destroyed && s->fonts[j]->id==j);return s->fonts[i]->reason==2;}
namespace comphelper { bool IsFuzzing(){return true;} }
struct FontCfgWrapper {
    FcFontSet* current;
    static FontCfgWrapper& get(){static FontCfgWrapper w{}; return w;}
    FcFontSet* getFontSet(){return current;}
    void replaceFontSet(FcFontSet* next){delete current;current=next;}
};
struct Font {int m_aFontFile;};
struct PrintFontManager {
    int m_nNextFontID=1;
    std::map<int,Font> m_aFonts;
    std::map<int,std::set<int>> m_aFontFileToFontID;
    std::optional<Font> fontFromFcPattern(FcPattern* f){
        if(f->reason==3)return {};
        return Font{f->id};
    }
    void countFontconfigFonts();
};
#define SAL_INFO(tag,expr)
struct SalLayoutGlyphsCache {
    std::optional<int> mLastTemporaryKey{1},mLastSubstringKey{1};
    struct Glyphs{bool live=true;void Invalidate(){live=false;}} mLastTemporaryGlyphs;
    std::vector<int> mCachedGlyphs{1};
    void clear();
    void lookup(int key);
};
'''
main = r'''
int main(){
    for(int mask=0;mask<4096+8;++mask){
        PrintFontManager mgr;
        auto& set=FontCfgWrapper::get().current;
        set=new FcFontSet;
        created=retained=released=0;
        auto* initial=set;
        std::vector<FcPattern> p(mask<4096 ? 6 : 319);
        for(int i=0;i<int(p.size());++i){
            int reason=mask<4096 ? (mask>>(2*i))&3 :
                ((mask&1 && i==0) || (mask&2 && i==127) || (mask&4 && i>=128)) ? 2 : 0;
            p[i]={i,reason};
            FcFontSetAdd(set,&p[i]);
        }
        mgr.countFontconfigFonts();
        int j=0;
        for(auto& f:p) if(!f.reason){
            assert(set->fonts[j]==&f);
            assert(mgr.m_aFonts.at(++j).m_aFontFile==f.id);
            assert(mgr.m_aFontFileToFontID.at(f.id).count(j));
        }
        assert(set->nfont==j && mgr.m_nNextFontID==j+1);
        assert(created==!changed);
        assert(retained==(changed ? 0 : j));
        if(changed){
            assert(initial==set && released==int(p.size())-j);
            for(auto& f:p) assert(f.destroyed==bool(f.reason));
        }
        FcFontSetDestroy(set);
    }
    SalLayoutGlyphsCache cache;
    if(changed){
        cache.lookup(1);
        assert(cache.mLastTemporaryGlyphs.live && cache.mLastTemporaryKey==1);
        cache.lookup(2);
        assert(!cache.mLastTemporaryGlyphs.live && !cache.mLastTemporaryKey);
        cache.mLastTemporaryGlyphs.live=true;
        cache.lookup(3);
        assert(!cache.mLastTemporaryGlyphs.live);
        cache=SalLayoutGlyphsCache{};
    }
    cache.clear();
    assert(cache.mCachedGlyphs.empty());
    assert(cache.mLastTemporaryGlyphs.live!=changed);
    assert(cache.mLastTemporaryKey.has_value()!=changed);
    assert(cache.mLastSubstringKey.has_value()!=changed);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for f in {changes['fonts'], changes['glyphs'], budget['schema'], budget['runs'], budget['fonts'],
              budget['lru'], budget['glyph_header']}:
        (root/f).parent.mkdir(parents=True,exist_ok=True)
        (root/f).write_text(source(f))
    budget['adapt'](root)
    for mode in ('control', 'candidate'):
        if mode == 'candidate':
            changes['adapt'](root)
        fonts = (root/changes['fonts']).read_text()
        glyphs = (root/changes['glyphs']).read_text()
        enumeration = fonts[fonts.index('void PrintFontManager::countFontconfigFonts()'):
                            fonts.index('void PrintFontManager::deinitFontconfig()')]
        clear = glyphs[glyphs.index('void SalLayoutGlyphsCache::clear()'):
                       glyphs.index('SalLayoutGlyphsCache* SalLayoutGlyphsCache::self()')]
        assert ('GetLayoutGlyphs(outputDevice, text, 0, text.getLength(),' in glyphs) == (mode=='control')
        assert 'impl->capacity()' in glyphs
        lookup = '(void)key;'
        if mode == 'candidate':
            lookup = glyphs[glyphs.index('    if (!mLastTemporaryKey ||'):
                            glyphs.index('    GlyphsCache::const_iterator it = mCachedGlyphs.find(key);')]
        clear += 'void SalLayoutGlyphsCache::lookup(int key){'+lookup+'}'
        binary = root/mode
        subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-fno-sanitize-recover=all','-Wall','-Wextra','-Werror','-Wno-unused-but-set-variable',
                        '-x','c++','-','-o',binary], input=support+enumeration+clear+
                       'constexpr bool changed='+str(mode=='candidate').lower()+';\n'+main,
                       text=True,check=True)
        subprocess.run([binary],check=True)
        print(mode, '4104 font sets and cache reset passed')
