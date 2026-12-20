"""Run the actual renderer cache with counted Cairo faces and a live context."""
from pathlib import Path
import subprocess
import sys
import tempfile

stub = r'''
#include <algorithm>
#include <memory>
#include <memory_resource>
#include <vector>
#include <cairo.h>
#include <cassert>
#include <cstdio>
#include <string>
using sal_Int32 = int;
using OUString = std::string;
using FT_Face = void*;
struct FontConfigFontOptions;
namespace rtl { struct OStringBuffer { void append(int) {} void append(const char*) {} }; }
struct CacheOwner {
    virtual ~CacheOwner() = default;
    virtual bool dropCaches() = 0;
    virtual OUString getCacheName() const = 0;
    virtual void dumpState(rtl::OStringBuffer&) = 0;
    static auto& GetMemoryResource() { return *std::pmr::get_default_resource(); }
};
'''
test = r'''
int main() {
    cairo_surface_t* surface = cairo_image_surface_create(CAIRO_FORMAT_A8, 24, 24);
    auto* cr = cairo_create(surface);
    auto* face = cairo_user_font_face_create();
    assert(cairo_font_face_status(face) == CAIRO_STATUS_SUCCESS);
    cairo_set_font_face(cr, face);
    unsigned baseline = cairo_font_face_get_reference_count(face);
    int ids[12]{};
    {
        CairoFontsCache cache;
        for (int j = 0; j < 12; ++j) {
            CairoFontsCache::CacheId key{&ids[j], nullptr, false, false};
            cache.CacheFont(cairo_font_face_reference(face), key);
            assert(cache.FindCachedFont(key) == face);
        }
        assert(cairo_font_face_get_reference_count(face) == baseline+8);
        assert(!cache.FindCachedFont({&ids[0], nullptr, false, false}));
        assert(static_cast<CacheOwner&>(cache).dropCaches());
        assert(static_cast<CacheOwner&>(cache).dropCaches());
        assert(cairo_get_font_face(cr) == face);
        auto count = cairo_font_face_get_reference_count(face);
        if (count != baseline) {
            std::fprintf(stderr, "cache clear retained %u face references\n", count-baseline);
            return 3;
        }
        cache.CacheFont(cairo_font_face_reference(face), {&ids[0], nullptr, true, true});
    }
    assert(cairo_font_face_get_reference_count(face) == baseline);
    cairo_destroy(cr);
    cairo_surface_destroy(surface);
    assert(cairo_font_face_get_reference_count(face) == 1);
    cairo_font_face_destroy(face);
    cairo_debug_reset_static_data();
}
'''
flags = subprocess.check_output(['pkg-config','--cflags','--libs','cairo'], text=True).split()
source = Path(sys.argv[1]).read_text()
start = source.index('class CairoFontsCache :')
stop = source.index('\nnamespace\n{', start)
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'faces'
    subprocess.run(['c++','-std=c++17','-O1','-x','c++','-','-o',exe,*flags],
                   input=stub+'namespace {\n'+source[start:stop]+test, text=True, check=True)
    sys.exit(subprocess.run([exe]).returncode)
