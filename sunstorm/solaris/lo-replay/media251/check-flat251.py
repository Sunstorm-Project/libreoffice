"""Check the indexed upload branch against exact and inexact palette colors."""
from pathlib import Path
import runpy
import subprocess
import tempfile

here = Path(__file__).resolve().parent
generate = runpy.run_path(str(here/'flat-upload251.py'))['generate']
stub = '''static const int8_t dither_pattern
x0 = dst_x + surface->base.device_transform.x0;
out_pixel = _pseudocolor_from_rgb888_dither (visual_info, r, g, b, dither_adjustment);'''
source = generate('surface', stub)
helper, branch = source.split('static const int8_t dither_pattern')
decl, branch = branch.split('x0 = dst_x + surface->base.device_transform.x0;')
test = r'''
#include <stdint.h>
#include <assert.h>
typedef struct {struct {uint8_t a,r,g,b;} colors[256];} cairo_xlib_visual_info_t;
HELPER
static int calls;
static unsigned _pseudocolor_from_rgb888_dither(cairo_xlib_visual_info_t *v,
                                                int r,int g,int b,int phase) {
    ++calls;
    assert(phase==0);
    return 19;
}
int main(void) {
    flat_visual251 v={0}, duplicate={0};
    cairo_xlib_visual_info_t *visual_info=&v.base;
    assert(sizeof(v)-sizeof(v.base)==512);
    for(int i=0;i<256;++i) {
        v.base.colors[i].r=i;
        v.base.colors[i].g=178;
        v.base.colors[i].b=195;
    }
    flat_build251(&v.base);
    flat_build251(&duplicate.base);
    assert(flat_exact251(&duplicate.base,0,0,0)==0);
    assert(flat_exact251(&duplicate.base,174,178,195)==-1);
    assert(flat_exact251(&duplicate.base,128,0,1)==-1);
    DECL
    for(int i=0;i<=256;++i) {
        int r=i&255,g=i==256?179:178,b=195;
        for(int dither_adjustment=-128;dither_adjustment<128;dither_adjustment+=16) {
            unsigned out_pixel;
            BRANCH
            assert(out_pixel==(i==256?19:i));
        }
    }
    assert(calls==1);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'palette'
    subprocess.run(['cc','-std=c99','-O2','-x','c','-','-o',exe], check=True,
                   input=test.replace('HELPER',helper).replace('DECL',decl).replace('BRANCH',branch),
                   text=True)
    subprocess.run([exe], check=True)
    print('256 indices, duplicate colors, misses and 16 phases passed')
