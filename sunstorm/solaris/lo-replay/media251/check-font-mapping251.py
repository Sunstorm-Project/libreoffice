"""Run the actual old and new mapping, variation and blob methods on Linux."""
from pathlib import Path
import shlex
import subprocess
import tempfile

root = Path('/src/vcl/unx/generic/glyphs')
setup = r'''
#include <algorithm>
#include <cassert>
#include <climits>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <memory>
#include <optional>
#include <string>
#include <type_traits>
#include <vector>
#include <sys/stat.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <ft2build.h>
#include FT_FREETYPE_H
#include FT_MULTIPLE_MASTERS_H
#include FT_MODULE_H
#include <cstdlib>
#include <unordered_map>
std::unordered_map<void*,size_t> sizes;
long live;
void* allocFT(FT_Memory,long n) {
    auto p=std::malloc(n);
    assert(p && sizes.emplace(p,n).second);
    live+=n;
    return p;
}
void freeFT(FT_Memory,void* p) {
    if (!p) return;
    live-=sizes.at(p);
    sizes.erase(p);
    std::free(p);
}
void* resizeFT(FT_Memory,long old,long n,void* p) {
    if (!p) return allocFT(nullptr,n);
    assert(sizes.at(p)==size_t(old));
    sizes.erase(p);
    auto q=std::realloc(p,n);
    assert(q && sizes.emplace(q,n).second);
    live+=n-old;
    return q;
}
long retained,blocks;
bool sample;
#include <hb.h>
#include <hb-ot.h>
#define SAL_INFO(...)
#define SAL_WARN(...)
#define wrap_fstat fstat
#define wrap_open open
#define wrap_close close
#define wrap_dup dup
#define dlFT_Done_MM_Var FT_Done_MM_Var
int mappings;
bool failMap;
void* wrap_mmap(int size,int fd,intptr_t*) {
    if (failMap) return MAP_FAILED;
    void* p=mmap(nullptr,size,PROT_READ,MAP_SHARED,fd,0);
    if (p!=MAP_FAILED) ++mappings;
    return p;
}
void wrap_munmap(void* p,int n,intptr_t) { assert(!munmap(p,n)); --mappings; }
namespace comphelper {
template<class F> struct ScopeGuard { F fn; explicit ScopeGuard(F f):fn(f){} ~ScopeGuard(){fn();} };
}
namespace o3tl { unsigned make_unsigned(int n) {return unsigned(n);} }
using sal_uInt32=uint32_t;
struct OString {
    std::string value;
    const char* getStr() const {return value.c_str();}
};
struct FontMapping251;
struct FreetypeFontFile {
    OString maNativeFileName;
    FreetypeFontFile(std::string path):maNativeFileName{path}{}
    const OString& GetFileName() const {return maNativeFileName;}
#if UPDATED
    std::weak_ptr<FontMapping251> mxMapping;
    std::shared_ptr<FontMapping251> Map();
#else
    int mnRefCount=0, mnFileSize=0;
    intptr_t mnHandle=0;
    unsigned char* mpFileMap=nullptr;
    int GetFileSize() const {return mnFileSize;}
    unsigned char* GetBuffer() const {return mpFileMap;}
    bool Map();
    void Unmap();
#endif
};
FT_Library aLibFT;
struct FreetypeFontInfo {
    FreetypeFontFile* mpFontFile;
    int mnFaceVariation=0, mnFaceNum=0, mnRefCount=0;
    FT_Face maFaceFT=nullptr;
    std::shared_ptr<FontMapping251> mxFaceMapping;
    int GetFontFaceVariation() const {return mnFaceVariation;}
    FT_Face GetFaceFT();
    void ReleaseFaceFT();
};
namespace vcl::font { struct Variation { unsigned nTag; double fValue; }; }
struct LogicalFontInstance {};
struct FreetypeFontFace {
    FreetypeFontInfo* mpFreetypeFontInfo;
    mutable std::optional<std::vector<vcl::font::Variation>> mxVariations;
    const std::vector<vcl::font::Variation>& GetVariations(const LogicalFontInstance&) const;
};
'''
tests = r'''
int mapped(const std::string& path) {
    std::ifstream maps("/proc/self/maps");
    std::string line;
    int count=0;
    while (std::getline(maps,line)) if (line.find(path)!=std::string::npos) ++count;
    return count;
}
void exercise(std::string path,int variation) {
    long base=live, start=sizes.size();
    FreetypeFontFile file(path);
    FreetypeFontInfo info{&file,variation};
    FreetypeFontFace face{&info};
    auto ft=info.GetFaceFT();
    assert(ft && ft==info.GetFaceFT());
    auto hb=CreateHbBlob(&file);
    unsigned len;
    auto buffer=hb_blob_get_data(hb,&len);
    assert(len && buffer);
    const auto& axes=face.GetVariations({});
    assert(&axes==&face.GetVariations({}));
    std::cerr << path << " bytes=" << len << " refs=" << info.mnRefCount
              << " maps=" << mapped(path) << " axes=" << axes.size();
#if UPDATED
    assert(info.mnRefCount==2 && mapped(path)==1);
    assert(reinterpret_cast<const char*>(info.mxFaceMapping->data)==buffer);
#else
    assert(info.mnRefCount==3);
#endif
    auto hface=hb_face_create(hb,0);
    auto font=hb_font_create(hface);
    hb_ot_font_set_funcs(font);
    auto run=hb_buffer_create();
    hb_buffer_add_utf8(run,"abc",-1,0,-1);
    hb_buffer_guess_segment_properties(run);
    hb_shape(font,run,nullptr,0);
    unsigned count;
    auto glyphs=hb_buffer_get_glyph_infos(run,&count);
    auto positions=hb_buffer_get_glyph_positions(run,nullptr);
    assert(count==3 && !FT_Set_Pixel_Sizes(ft,0,14));
    for (unsigned i=0;i<count;++i) {
        std::cout << glyphs[i].codepoint << ' ' << positions[i].x_advance << ' ';
        assert(!FT_Load_Glyph(ft,glyphs[i].codepoint,FT_LOAD_RENDER));
        auto& bm=ft->glyph->bitmap;
        std::cout << bm.width << ' ' << bm.rows << ' ';
        if (bm.rows) std::cout.write(reinterpret_cast<const char*>(bm.buffer),bm.rows*bm.pitch);
    }
    hb_buffer_destroy(run);
    hb_font_destroy(font);
    hb_face_destroy(hface);
    hb_blob_destroy(hb);
    info.ReleaseFaceFT();
    info.ReleaseFaceFT();
    std::cerr << " remaining=" << mapped(path) << '\n';
    if (sample) {
        retained+=live-base;
        blocks+=long(sizes.size())-start;
    }
#if !UPDATED
    assert(info.mnRefCount==1 && mapped(path)==1);
    info.ReleaseFaceFT(); // compensate for the old leak after observing it
#endif
    assert(!mapped(path) && !info.mnRefCount && !mappings);
}
int main(int argc,char** argv) {
    FT_MemoryRec_ memory{nullptr,allocFT,freeFT,resizeFT};
    assert(!FT_New_Library(&memory,&aLibFT));
    FT_Add_Default_Modules(aLibFT);
    exercise(argv[1],0);
    exercise(argv[1],1); // non-variable face, axis query failure
    exercise(argv[2],1);
    exercise(argv[3],0);
    sample=true;
    for (int i=7;i<argc;++i) exercise(argv[i],0);
    std::cerr << argc-7 << " bundled fonts retained FT bytes=" << retained
              << " live blocks=" << blocks << '\n';
#if UPDATED
    int fd=open(argv[1],O_RDONLY);
    assert(fd>=0 && lseek(fd,9,SEEK_SET)==9);
    hb_blob_t* table;
    {
        FreetypeFontFile file("/:FD:/"+std::to_string(fd));
        auto blob=CreateHbBlob(&file);
        assert(lseek(fd,0,SEEK_CUR)==9);
        close(fd);
        auto face=hb_face_create(blob,0);
        table=hb_face_reference_table(face,HB_TAG('h','e','a','d'));
        hb_face_destroy(face);
        hb_blob_destroy(blob);
        FreetypeFontInfo info{&file};
        assert(info.GetFaceFT() && mappings==1);
        info.ReleaseFaceFT();
    }
    assert(hb_blob_get_length(table)>=54 && mappings==1);
    assert(hb_blob_get_data(table,nullptr)[0]==0);
    hb_blob_destroy(table);
    assert(!mappings);
    FreetypeFontFile file(argv[1]);
    FreetypeFontInfo info{&file};
    failMap=true;
    assert(!info.GetFaceFT());
    info.ReleaseFaceFT();
    failMap=false;
    assert(info.GetFaceFT());
    info.ReleaseFaceFT();
    for (int i=4;i<7;++i) {
        FreetypeFontFile invalid(argv[i]);
        FreetypeFontInfo bad{&invalid,1};
        FreetypeFontFace trial{&bad};
        assert(trial.GetVariations({}).empty());
        assert(!bad.mnRefCount && !mappings);
    }
#endif
    assert(!FT_Done_Library(aLibFT));
    assert(!live && sizes.empty());
}
'''


def methods(s, updated):
    def part(a,b):
        start = s.index(a)
        return s[start:s.index(b,start)]
    return (part('struct FontMapping251 final' if updated else 'bool FreetypeFontFile::Map()',
                 'FreetypeFontInfo::FreetypeFontInfo(')
            + part('FT_FaceRec_* FreetypeFontInfo::GetFaceFT()', 'void FreetypeFontInfo::AnnounceFont')
            + part('hb_blob_t* CreateHbBlob(', '\n}\n\nhb_face_t* FreetypeFontFace::GetHbFace')
            + part('const std::vector<vcl::font::Variation>& FreetypeFontFace::GetVariations(',
                   '// FreetypeFont\n'))


with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    (work/'empty').touch()
    (work/'invalid').write_bytes(b'not a font')
    fonts = ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
             '/tmp/check/workdir/UnpackedTarball/harfbuzz/test/api/fonts/Roboto-Variable.abc.ttf',
             '/tmp/check/instdir/share/fonts/truetype/opens___.ttf',
             work/'empty', work/'invalid', work/'absent']
    flags = shlex.split(subprocess.check_output(
        ['pkg-config','--cflags','--libs','harfbuzz','freetype2'],text=True))
    bundled = sorted(Path('truetype').glob('*.ttf'))
    assert len(bundled)==13
    fonts.extend(p.resolve() for p in bundled)
    outputs = []
    for updated, base in enumerate((root, Path.cwd())):
        text = (base/'freetype_glyphcache.cxx').read_text()
        source = setup + methods(text, updated) + tests
        exe = work/f'probe{updated}'
        subprocess.run(['g++','-std=c++20',f'-DUPDATED={updated}','-x','c++','-',*flags,
                        '-o',exe],input=source,text=True,check=True)
        outputs.append(subprocess.check_output([exe,*fonts]))
    assert outputs[0] == outputs[1] and outputs[0]
    print(len(outputs[0]), 'identical bytes of glyph IDs, advances and raster samples')
