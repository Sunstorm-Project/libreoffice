"""Exercise generated render option pruning before and after a cache copy."""
from pathlib import Path
import os
import runpy
import shlex
import subprocess
import sys
import tempfile

ops = runpy.run_path(str(Path(__file__).resolve().parent.parent/'font-demand.py'))
text = ops['discover']((Path(sys.argv[1])/ops['fonts']).read_text())
begin = text.index('        for (const char* key : { FC_CHARSET')
end = text.index('        rWrapper.m_aCachedFontOptions.cache', begin)
deleter = text[text.index('struct FcPatternDeleter'):text.index('class CachedFontConfigFontOptions')]
owner = 'if (FcPatternUniquePtr match251{pResult})'
assert text.count(owner)==2
code = r'''
#include <fontconfig/fontconfig.h>
#include <cairo-ft.h>
#include <cassert>
#include <cstdio>
#include <vector>
#include <algorithm>
#include <memory>
// OWNER_TYPES
static void prune(FcPattern* pResult) {
''' + text[begin:end] + r'''
}
static std::vector<unsigned char> render(FcPattern* p, const FcChar8* file, int size, bool bold) {
    FcPatternDel(p, FC_FILE);
    assert(FcPatternAddString(p, FC_FILE, file));
    FcPatternDel(p, FC_INDEX);
    assert(FcPatternAddInteger(p, FC_INDEX, 0));
    FcPatternDel(p, FC_EMBOLDEN);
    assert(FcPatternAddBool(p, FC_EMBOLDEN, bold));
    FcPatternDel(p, FC_FONT_VARIATIONS);
    auto* face = cairo_ft_font_face_create_for_pattern(p);
    assert(!cairo_font_face_status(face));
    std::vector<unsigned char> data(480*64);
    auto* surface = cairo_image_surface_create_for_data(data.data(), CAIRO_FORMAT_A8, 480, 64, 480);
    auto* cr = cairo_create(surface);
    cairo_set_font_face(cr, face);
    cairo_set_font_size(cr, size);
    cairo_move_to(cr, 3, 40);
    cairo_show_text(cr, "Sunstorm 1,234.50 fi  Wj");
    cairo_surface_flush(surface);
    assert(!cairo_status(cr) && !cairo_surface_status(surface));
    assert(std::any_of(data.begin(),data.end(),[](auto x){return x!=0;}));
    cairo_destroy(cr);
    cairo_surface_destroy(surface);
    cairo_font_face_destroy(face);
    return data;
}
int main(int argc, char** argv) {
    assert(argc > 1);
    unsigned before=0, after=0, checks=0;
    auto* cfg = FcConfigCreate();
    for (int i=1; i<argc; ++i) {
        auto file = reinterpret_cast<const FcChar8*>(argv[i]);
        int count;
        auto* font = FcFreeTypeQuery(file, 0, nullptr, &count);
        assert(font && count == 1);
        FcFontSet* inventory = FcFontSetCreate();
        FcPatternReference(font);
        assert(FcFontSetAdd(inventory,font));
        for (int size : {9,14,24}) for (int aa : {0,1}) {
            auto* pattern = FcPatternCreate();
            assert(FcPatternAddDouble(pattern, FC_PIXEL_SIZE, size));
            assert(FcPatternAddBool(pattern, FC_ANTIALIAS, aa));
            FcDefaultSubstitute(pattern);
            FcResult status;
            auto* pResult = FcFontSetMatch(cfg,&inventory,1,pattern,&status);
            assert(status==FcResultMatch && pResult);
            FcFontSet* wrapped = FcFontSetCreate();
            assert(FcFontSetAdd(wrapped,FcPatternDuplicate(pResult)));
            // OWNER_CONDITION
            {
                assert(FcPatternEqual(wrapped->fonts[0],match251.get()));
                assert(render(wrapped->fonts[0],file,size,false)==render(match251.get(),file,size,false));
            }
            else assert(false);
            FcFontSetDestroy(wrapped);
            auto* result = FcFontRenderPrepare(cfg,pattern,font);
            assert(result);
            auto* compact = FcPatternDuplicate(result);
            prune(compact);
            before += FcPatternObjectCount(result);
            after += FcPatternObjectCount(compact);
            assert(FcPatternObjectCount(compact) < FcPatternObjectCount(result));
            auto* cached = FcPatternDuplicate(compact);
            assert(FcPatternEqual(compact,cached));
            for (int hit : {0,1}) {
                auto* reference = FcPatternDuplicate(result);
                auto* candidate = hit ? FcPatternDuplicate(cached) : compact;
                assert(render(reference,file,size,hit)==render(candidate,file,size,hit));
                FcPatternDestroy(reference);
                FcPatternDestroy(candidate);
                ++checks;
            }
            FcPatternDestroy(cached);
            FcPatternDestroy(result);
            FcPatternDestroy(pattern);
        }
        FcFontSetDestroy(inventory);
        FcPatternDestroy(font);
    }
    FcConfigDestroy(cfg);
    cairo_debug_reset_static_data();
    FcFini();
    std::printf("%u matched A8 render pairs, fields %u -> %u\n",checks,before,after);
}
'''
code = code.replace('// OWNER_TYPES',deleter).replace('// OWNER_CONDITION',owner)
with tempfile.TemporaryDirectory() as directory:
    exe = Path(directory)/'render'
    flags = shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','cairo-ft','fontconfig'],text=True))
    subprocess.run(['c++','-std=c++17','-O2','-x','c++','-','-o',exe,*flags],
                   input=code,text=True,check=True)
    subprocess.run([exe,*sorted(Path(sys.argv[2]).resolve().glob('*.ttf'))],check=True,
                   env=dict(os.environ,XDG_CACHE_HOME=directory))
