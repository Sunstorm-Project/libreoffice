"""Drive the actual strip loop with instrumented X image and clip stand-ins."""
from pathlib import Path
import subprocess
import tempfile

source = Path(__file__).with_name('paint-bands251.inc').read_text()
helper = source[source.index('static int\nband_rows251'):source.index('/* A drawable')]
loop = source[source.index('static cairo_int_status_t\npaint_bands251'):]
code = r'''
#include <assert.h>
#include <stddef.h>
#define MIN(x,y) ((x)<(y)?(x):(y))
enum {CAIRO_INT_STATUS_SUCCESS, CAIRO_FORMAT_RGB24, CAIRO_OPERATOR_OVER,
      CAIRO_OPERATOR_SOURCE, PseudoColor};
typedef int cairo_int_status_t;
typedef struct {int status, serial;} cairo_surface_t;
typedef struct {int x,y,width,height;} cairo_rectangle_int_t;
typedef struct {int class;} Visual;
typedef struct {cairo_surface_t base; int shm; Visual *visual;} cairo_xlib_surface_t;
typedef struct {cairo_surface_t base; int width,height,format;} cairo_image_surface_t;
typedef struct {int x0,y0;} Matrix;
typedef struct {Matrix matrix;} cairo_pattern_t;
typedef struct {cairo_pattern_t base; cairo_surface_t *surface;} cairo_surface_pattern_t;
typedef struct {
    cairo_surface_pattern_t source_pattern;
    cairo_surface_t *surface;
    int op,clip;
} cairo_composite_rectangles_t;
static Visual visual = {PseudoColor};
static cairo_xlib_surface_t dst = {{0,0},0,&visual};
static cairo_surface_t src;
static cairo_image_surface_t in,out;
static int mapped,uploads,paints,unmapped,reads,y,fail,format;
static cairo_image_surface_t *_cairo_surface_map_to_image(cairo_surface_t *s, cairo_rectangle_int_t *r) {
    int input = s == &src;
    assert(s == &dst.base || input);
    assert(r->x == 9 + (input ? -4 : 0) && r->y == y + (input ? 17 : 0));
    assert(r->width == 1152 && r->height == MIN(16,905-y));
    if (input) {
        ++mapped;
        in = (cairo_image_surface_t){{0,1},r->width,r->height,format};
        return &in;
    }
    ++reads;
    return &out;
}
static int _cairo_surface_unmap_image(cairo_surface_t *s, cairo_image_surface_t *i) {
    if (s == &src) {
        assert(i == &in && !i->base.serial);
        ++unmapped;
        y += i->height;
        return fail == 2 ? 42 : 0;
    }
    assert(s == &dst.base && i == &out);
    return 0;
}
static int _cairo_clip_contains_rectangle(int clip,cairo_rectangle_int_t *r) {
    return r->y >= clip;
}
static void cairo_matrix_init_translate(Matrix *m,int x,int yy) {
    m->x0=x; m->y0=yy;
}
static int _cairo_surface_offset_paint(cairo_surface_t *s,int x,int yy,int op,
                                       cairo_pattern_t *p,int clip) {
    assert(s == &out.base && x == 9 && yy == y);
    assert(p->matrix.x0 == -x && p->matrix.y0 == -y);
    assert(((cairo_surface_pattern_t *)p)->surface == &in.base);
    ++paints;
    return 0;
}
static int _cairo_xlib_surface_draw_image(cairo_xlib_surface_t *s,cairo_image_surface_t *i,
                                          int sx,int sy,int w,int h,int x,int yy) {
    assert(s == &dst && i == &in && !sx && !sy);
    assert(w == in.width && h == in.height && x == 9 && yy == y);
    ++uploads;
    return fail == 1 ? 41 : 0;
}
''' + helper + loop + r'''
int main(void) {
    for (int test=0;test<9;++test) {
        cairo_composite_rectangles_t e = { .surface=&dst.base, .op=CAIRO_OPERATOR_OVER };
        e.source_pattern.base.matrix = (Matrix){-4,17};
        cairo_rectangle_int_t area = {9,5,1152,900};
        mapped=uploads=paints=reads=unmapped=0;
        y=5;
        dst.shm=test==2;
        visual.class=test==3 ? 0 : PseudoColor;
        format=test==4 ? 0 : CAIRO_FORMAT_RGB24;
        if (test==1) e.op=CAIRO_OPERATOR_SOURCE;
        if (test==5) e.op=99;
        if (test==6) e.clip=6;
        fail=test>=7 ? test-6 : 0;
        int status=paint_bands251(&e,area,&src);
        assert(mapped == unmapped && paints == reads && uploads+reads == mapped);
        if (fail) {
            assert(status == 40+fail && uploads == 1 && !reads);
        } else {
            assert(!status && y==905 && mapped==57);
            assert(reads == (test<2 ? 0 : test==6 ? 1 : 57));
        }
    }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'upload'
    subprocess.run(['cc','-std=c11','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c','-', '-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('Nine strip upload, readback, clipping and failure cases passed')
