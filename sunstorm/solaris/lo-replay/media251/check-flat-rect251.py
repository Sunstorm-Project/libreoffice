"""Verify native-word subrectangles against an independent palette scan."""
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).resolve().parent
code = r'''
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <assert.h>
typedef struct { struct { uint8_t a,r,g,b; } colors[256]; } cairo_xlib_visual_info_t;
static unsigned _pseudocolor_from_rgb888_dither (cairo_xlib_visual_info_t *v,
                                                int r,int g,int b,int adjustment) {
    assert(adjustment == 0);
    return (r ^ g ^ b) & 255;
}
''' + (here/'flat-index251.inc').read_text() + '\n' + (here/'flat-rect251.inc').read_text() + r'''
static unsigned reference(cairo_xlib_visual_info_t *v, uint32_t word) {
    unsigned r=(word>>16)&255,g=(word>>8)&255,b=word&255;
    for (int i=0;i<256;i++)
        if (v->colors[i].r==r && v->colors[i].g==g && v->colors[i].b==b)
            return i;
    return _pseudocolor_from_rgb888_dither(v,r,g,b,0);
}
int main(void) {
    flat_visual251 v={0};
    for (int i=0;i<256;i++) {
        v.base.colors[i].r=i;
        v.base.colors[i].g=72;
        v.base.colors[i].b=11;
    }
    v.base.colors[211]=v.base.colors[0];
    flat_build251(&v.base);
    enum { W=267, H=13, Stride=W*4+12 };
    unsigned char data[Stride*H+1], copy[sizeof(data)], dst[W*H+16];
    memset(data,0,sizeof(data));
    for (int y=0;y<H;y++) for (int x=0;x<W;x++) {
        uint32_t c=(y%2 ? 0xff000000u : 0u) |
            (y%3 ? (((x&255u)<<16)|0x480bu) : (x/5)*173u);
        unsigned char *p=data+1+y*Stride+4*x;
        for (int k=0;k<4;k++) {
#ifdef WORDS_BIGENDIAN
            p[3-k]=c>>(8*k);
#else
            p[k]=c>>(8*k);
#endif
        }
    }
    memcpy(copy,data,sizeof(data));
    for (int sign=-1;sign<=1;sign+=2) for (int width=1;width<=261;width++) {
        int pitch=(width+3)&~3;
        const unsigned char *src=data+1+(sign<0 ? (H-1)*Stride : 0);
        memset(dst,0xcd,sizeof(dst));
        flat_rect251(&v.base,src,sign*Stride,3,2,width,9,dst+1,pitch);
        for (int y=0;y<9;y++) {
            for (int x=0;x<width;x++) {
                unsigned int xx=x+3, yy=sign>0 ? 2+y : H-3-y;
                uint32_t word=yy%3 ? (((xx&255u)<<16)|0x480bu) : (xx/5)*173u;
                assert(dst[1+y*pitch+x]==reference(&v.base,word));
            }
            for (int x=width;x<pitch;x++) assert(!dst[1+y*pitch+x]);
        }
        assert(dst[0]==0xcd && dst[1+9*pitch]==0xcd);
        assert(memcmp(copy,data,sizeof(data))==0);
    }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'rect'
    for endian in ('-DWORDS_BIGENDIAN', '-UWORDS_BIGENDIAN'):
        subprocess.run(['cc',endian,'-std=c11','-O1','-fsanitize=address,undefined',
                        '-fno-sanitize-recover=all','-x','c','-', '-o',exe],
                       input=code,text=True,check=True)
        subprocess.run([exe],check=True)
print('522 palette rectangles per byte order passed, including negative stride and unaligned input')
