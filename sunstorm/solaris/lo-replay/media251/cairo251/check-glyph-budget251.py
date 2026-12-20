"""Exercise the pinned private Cairo on an isolated native build only."""
from pathlib import Path
import subprocess
import runpy

tune = runpy.run_path(str(Path(__file__).with_name("glyph-budget251.py")))["tune"]

probe = r'''
#include <cairo.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
extern void metrics251(unsigned long *, unsigned long *, unsigned long *);
int main(int argc, char** argv) {
    assert(argc == 2);
    int sizes = atoi(argv[1]);
    cairo_surface_t *s = cairo_image_surface_create(CAIRO_FORMAT_A8, 640, 256);
    cairo_t *cr = cairo_create(s);
    cairo_select_font_face(cr, "DejaVu Sans", CAIRO_FONT_SLANT_NORMAL, CAIRO_FONT_WEIGHT_NORMAL);
    for (int pass=0; pass<3; ++pass) {
        for (int j=0; j<sizes; ++j) {
            cairo_set_operator(cr, CAIRO_OPERATOR_CLEAR);
            cairo_paint(cr);
            cairo_set_operator(cr, CAIRO_OPERATOR_OVER);
            cairo_set_font_size(cr, 9.0 + j*0.375);
            cairo_glyph_t glyphs[95];
            for (int k=0; k<95; ++k) {
                glyphs[k].index = k+3;
                glyphs[k].x = 4 + k%16*39;
                glyphs[k].y = 34 + k/16*42;
            }
            cairo_show_glyphs(cr, glyphs, 95);
            assert(cairo_status(cr) == CAIRO_STATUS_SUCCESS);
            cairo_surface_flush(s);
            unsigned char *data = cairo_image_surface_get_data(s);
            assert(memchr(data, 255, 640*256));
            assert(fwrite(data, 640, 256, stdout) == 256);
        }
        unsigned long pages, idle, allocated;
        metrics251(&pages,&idle,&allocated);
        fprintf(stderr,"%lu/%lu/%lu ",pages,idle,allocated);
    }
    cairo_destroy(cr);
    cairo_surface_destroy(s);
    cairo_debug_reset_static_data();
    return 0;
}
'''
metrics = r'''
__attribute__((visibility("default")))
void metrics251(unsigned long *p, unsigned long *i, unsigned long *a)
{
    *p = cairo_scaled_glyph_page_cache.size;
    *i = cairo_scaled_font_map->num_holdovers;
    *a = allocations251;
}
'''
original = Path('original.c').read_text()
out = Path('source/src/cairo-scaled-font.c')
if original != out.read_text():
    raise ValueError('expected fresh native scratch copy')
Path('probe.c').write_text(probe)
control = {}
try:
    for pages, idle in [(512,256),(48,12),(64,16),(96,24),(128,32),(96,32),(64,32)]:
        text = tune(original, pages, idle).replace(
            'static cairo_cache_t cairo_scaled_glyph_page_cache;',
            'static unsigned long allocations251;\nstatic cairo_cache_t cairo_scaled_glyph_page_cache;')
        marker = '*scaled_glyph = &page->glyphs[page->num_glyphs++];'
        assert text.count(marker) == 2
        out.write_text(text.replace(marker,'++allocations251; '+marker)+metrics)
        subprocess.run(['ninja','-C','native','src/libcairo-lo.so.2.11804.4'],check=True,
                       stdout=subprocess.DEVNULL)
        subprocess.run(['cc','-Isource/src','-Inative/src','probe.c','-Lnative/src',
                        '-Wl,-rpath,'+str(Path('native/src').resolve()),'-lcairo-lo','-o','probe'],check=True)
        for n in (8,16,24,32,96):
            r = subprocess.run(['./probe', str(n)], capture_output=True)
            if r.returncode:
                raise ValueError(r.stderr)
            assert len(r.stdout) == 640*256*3*n
            if pages == 512:
                control[n] = r.stdout
            elif control[n] != r.stdout:
                raise ValueError(('pixels',pages,idle,n))
            rows = [tuple(map(int, cell.split('/'))) for cell in r.stderr.decode().split()]
            if len(rows) != 3 or any(p > pages or i > idle for p,i,_ in rows):
                raise ValueError(('cache accounting', pages, idle, n, rows))
            if (pages,idle) == (96,32) and n <= 32 and rows[-1][2] != rows[0][2]:
                raise ValueError(('lost glyph reuse', n, rows))
            print(pages,idle,n,r.stderr.decode(),flush=True)
finally:
    out.write_text(original)
    subprocess.run(['ninja','-C','native','src/libcairo-lo.so.2.11804.4'],check=True,
                   stdout=subprocess.DEVNULL)
