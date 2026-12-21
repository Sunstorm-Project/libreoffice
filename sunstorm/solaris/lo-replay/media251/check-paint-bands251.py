"""Compare clipped, translated raster strips using native Cairo image surfaces."""
from pathlib import Path
import shlex
import subprocess
import tempfile

source = Path(__file__).with_name('paint-bands251.inc').read_text()
helper = source[source.index('static int\nband_rows251'):source.index('/* A drawable')]
code = r'''
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <cairo.h>
''' + helper + r'''
static void draw(uint32_t *dst, uint32_t *src, int w, int h, int rows) {
    int stride = (w+14)*4;
    for (int y=0; y<h; y+=rows) {
        int height = h-y < rows ? h-y : rows;
        cairo_surface_t *from = cairo_image_surface_create_for_data(
            (unsigned char *)(src+(y+3)*(w+14)+7), CAIRO_FORMAT_RGB24, w, height, stride);
        cairo_surface_t *to = cairo_image_surface_create_for_data(
            (unsigned char *)(dst+(y+1)*(w+14)+2), CAIRO_FORMAT_RGB24, w, height, stride);
        cairo_t *cr = cairo_create(to);
        cairo_translate(cr,-2,-(y+1));
        cairo_rectangle(cr,4,5,w-7,h-9);
        cairo_rectangle(cr,2,1,12,h);
        cairo_clip(cr);
        cairo_set_source_surface(cr,from,2,y+1);
        cairo_paint(cr);
        cairo_set_source_rgb(cr,0.9,0.2,0.5);
        cairo_rectangle(cr,7,11,w-15,h-21);
        cairo_fill(cr);
        assert(cairo_status(cr)==CAIRO_STATUS_SUCCESS);
        cairo_destroy(cr);
        cairo_surface_destroy(to);
        cairo_surface_destroy(from);
    }
}
int main(void) {
    for (int w=1; w<=32767; ++w) {
        int r=band_rows251(w);
        assert(r>=8 && r<=64 && r%8==0);
        if (w<=3072) assert(4*w*r<=96*1024);
    }
    int widths[]={255,256,384,385,512,640,800,1024,1152,1280,1600,3072,3073};
    for (size_t i=0; i<sizeof(widths)/sizeof(widths[0]); ++i) {
        int w=widths[i], h=901;
        size_t n=(w+14)*(h+5);
        uint32_t *src=malloc(n*4), *a=calloc(n,4), *b=calloc(n,4);
        assert(src && a && b);
        for (size_t j=0; j<n; ++j) src[j]=0xff000000u | (uint32_t)(j*314159u);
        draw(a,src,w,h,64);
        draw(b,src,w,h,band_rows251(w));
        assert(memcmp(a,b,n*4)==0);
        free(src); free(a); free(b);
    }
}
'''
flags = shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','cairo'],text=True))
with tempfile.TemporaryDirectory() as temp:
    exe = Path(temp)/'paint'
    subprocess.run(['cc','-std=c11','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c','-',*flags,'-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('32767 widths checked and 13 clipped Cairo raster pairs matched')
