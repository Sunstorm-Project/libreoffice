"""Compare packed Cairo palette reads with Xlib's real XImage accessors."""
from pathlib import Path
import shlex
import subprocess
import tempfile

here = Path(__file__).resolve().parent
code = r'''
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <X11/Xlib.h>
#include <X11/Xutil.h>
typedef struct {struct {uint8_t a,r,g,b;} colors[256];} cairo_xlib_visual_info_t;
''' + (here/'flat-read251.inc').read_text() + r'''
int main(void) {
    cairo_xlib_visual_info_t info;
    for (int i=0;i<256;++i) {
        info.colors[i].a=255;
        info.colors[i].r=i;
        info.colors[i].g=255-i;
        info.colors[i].b=i^0xaa;
    }
    enum {H=7, W=1152, pitch=W+4};
    char data[H*pitch+1];
    uint32_t dst[H*pitch];
    int widths[]={1,3,4,7,16,31,255,256,257,511,1023,1152};
    for (int order=0;order<=1;++order)
    for (int pad=8;pad<=32;pad*=2)
    for (unsigned j=0;j<sizeof(widths)/sizeof(widths[0]);++j) {
        int w=widths[j];
        XImage img={0};
        img.width=w; img.height=H; img.format=ZPixmap;
        img.data=data+1; img.byte_order=order; img.bitmap_bit_order=order;
        img.bitmap_unit=32; img.bitmap_pad=pad;
        img.depth=8; img.bits_per_pixel=8;
        assert(XInitImage(&img) && img.bytes_per_line<=pitch);
        memset(data,0xcc,sizeof(data));
        memset(dst,0xff,sizeof(dst));
        for (int y=0;y<H;++y) for (int x=0;x<w;++x)
            XPutPixel(&img,x,y,(x+37*y)&255);
        assert(flat_read251(&img,&info,dst,pitch));
        for (int y=0;y<H;++y) {
            for (int x=0;x<w;++x) {
                uint32_t i=XGetPixel(&img,x,y);
                assert(i==((x+37*y)&255u));
                assert(dst[y*pitch+x]==((i<<16)|((255-i)<<8)|(i^0xaa)));
            }
            for (int x=w;x<pitch;++x) assert(dst[y*pitch+x]==UINT32_MAX);
        }
        assert(!flat_read251(&img,NULL,dst,pitch));
        assert(!flat_read251(&img,&info,dst,w-1));
        XImage bad=img;
        bad.xoffset=1; assert(!flat_read251(&bad,&info,dst,pitch));
        bad=img; bad.depth=4; assert(!flat_read251(&bad,&info,dst,pitch));
        bad=img; bad.format=XYPixmap; assert(!flat_read251(&bad,&info,dst,pitch));
        bad=img; bad.bits_per_pixel=16; assert(!flat_read251(&bad,&info,dst,pitch));
        bad=img; bad.bytes_per_line=w-1; assert(!flat_read251(&bad,&info,dst,pitch));
    }
}
'''
flags = shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','x11'],text=True))
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'read'
    subprocess.run(['cc','-std=c11','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c','-',*flags,'-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('72 native XImage cases matched XGetPixel and rejected unsupported layouts')
