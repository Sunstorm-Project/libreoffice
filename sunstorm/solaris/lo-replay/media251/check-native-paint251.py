"""Exercise the actual canvas and caption code against a bounded X recorder."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parent
canvas = (root / 'native-canvas251.inc').read_text()
button = (root / 'native-button-icon251.inc').read_text()
source = r"""
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned long Pixel,Drawable,Pixmap,Colormap;
typedef unsigned short Dimension;
typedef void *Widget,*XmFontList,*XmString,*GC;
typedef struct {short x,y;} XPoint;
typedef struct {Pixel pixel;unsigned short red,green,blue;} XColor;
typedef struct {int map_entries;} Visual;
typedef struct {int width,bits_per_pixel,bytes_per_line;char *data;} XImage;
struct canvas251 {
    int width,height,symbol;
    void *data;
    int (*begin)(void *,int,int,int,int,int,int);
    void (*end)(void *);
    void (*span)(void *,int,int,int,unsigned long *);
};
static unsigned char surface[64][64];
static int calls,paint_fg,queries,begins,ends,strings,pixmaps,gcs,draws,fail,text_width,text_height,images;
#define XtNumber(a) (sizeof(a)/sizeof((a)[0]))
#define None 0
#define XSetForeground(d,g,c) (assert(g),paint_fg=(c))
#define XSetBackground(d,g,c) assert((c)==3)
#define XCreateGC(d,p,m,a) (fail==3?NULL:(gcs++,(void *)1))
#define XFreeGC(d,g) (--gcs)
#define XFreePixmap(d,p) (--pixmaps)
#define XCreatePixmap(d,p,w,h,b) create(w,h)
static Pixmap create(int width,int height) {
    assert(width==(text_width && text_height?17+text_width:12) && height==(text_width && text_height>12?text_height:12));
    if(fail==2) return None;
    ++pixmaps;
    return 1;
}
#define XFillRectangle(d,p,g,x,y,w,h) fill(x,y,w,h)
static void fill(int x,int y,int width,int height) {
    int i;
    for(i=0;i<height;i++) memset(&surface[y+i][x],paint_fg,width);
}
#define XDrawPoints(d,p,g,a,n,m) points_out(a,n)
static void points_out(XPoint *p,int n) {
    assert(n>0 && n<=192);
    calls++;
    while(n--) surface[p[n].y][p[n].x]=paint_fg;
}
#define XQueryColors(d,m,c,n) (++queries,fail!=4)
static int lookups;
#define nearest_color251(c,n,r,g,b) (++lookups,(r)+(g)+(b))
#define XCreateImage(d,v,b,f,o,p,w,h,a,z) make_image(w)
static XImage *make_image(int width) {
    XImage *im=calloc(1,sizeof(*im));
    im->width=im->bytes_per_line=width;im->bits_per_pixel=8;
    images++;
    return im;
}
#define XDestroyImage(i) (free((i)->data),free(i),images--)
#define XPutImage(d,p,g,i,a,b,x,y,w,h) upload(i,x,y,w,h)
static void upload(XImage *im,int x,int y,int width,int height) {
    int j;
    for(j=0;j<height;j++) memcpy(&surface[y+j][x],im->data+j*im->bytes_per_line,width);
}
#define XtVaGetValues(w,a,t,b,f,z) (*(t)=(void *)1,strings++,*(f)=fail==5?NULL:(void *)1)
#define XmStringExtent(f,t,x,y) (*(x)=text_width,*(y)=text_height)
#define XmStringFree(t) (--strings)
#define XmStringDraw(d,p,f,t,g,x,y,w,a,b,z) check_text(x,y,w)
static void check_text(int x,int y,int width) {
    assert(x==17 && y==(text_height<12?(12-text_height)/2:0) && width==text_width && paint_fg==7);
    assert(surface[0][16]==3);
    draws++;
}
""" + canvas[canvas.index("struct paint_target251 {"):canvas.index("static void expose_canvas251")] + button[:button.index("static int paint_batch251")] + r"""
static int begin(void *p,int w,int h,int x,int y,int dx,int dy) {
    assert(w==12 && h==12 && !x && !y && dx==12 && dy==12);
    if(fail==1) return 0;
    begins++;
    return 1;
}
static void end(void *p) {ends++;}
static void span(void *p,int x,int y,int n,unsigned long *out) {
    int i;
    for(i=0;i<n;i++) out[i]=0xff000000UL+x+i+y;
}
/* Consecutive normal, selected and normal cells share one X palette.
   Test transparent, opaque and antialiased runs across strip boundaries. */
static void coverage_span(void *p,int x,int y,int n,unsigned long *out) {
    int i;
    for(i=0;i<n;i++) out[i]=i<8?0:i<16?0xff0b0000UL:0x80000000UL;
}
static void selection_colors(struct paint_target251 *target) {
    struct canvas251 c={24,17,0,NULL,begin,end,coverage_span};
    struct paint_cache251 cache={0};
    int i,j,k,old=queries;
    cache.colors[3].red=200<<8;
    cache.colors[7].red=40<<8;
    begin_paint251(&cache);
    lookups=0;
    for(k=0;k<6;k++) {
        int selected=(k/2)==1;
        int bg=selected?7:3;
        cache.background=bg;
        assert(paint_at251(1,&c,target,0,0,24,17,0,0,&cache));
        for(j=0;j<17;j++) for(i=0;i<24;i++) {
            int expected=i<8?bg:i<16?11:selected?19:99;
            if(surface[j][i]!=expected) {
                fprintf(stderr,"background %d x=%d y=%d got=%d expected=%d\n",
                        bg,i,j,surface[j][i],expected);
                exit(1);
            }
        }
        assert(gcs==1 && images==1 && queries==old+1);
    }
    assert(lookups<=6);
    end_paint251(&cache);
    assert(!gcs && !images);
}
int main(void) {
#include "symbol-masks251.inc"
    struct canvas251 c={0,0,0,NULL,begin,end,span};
    struct paint_cache251 cache;
    Visual visual={256};
    struct paint_target251 target={&visual,1};
    int size,clip,i,j,total=0;
    begin_paint251(&cache);
    cache.background=3;cache.foreground=7;
    for(c.symbol=1;c.symbol<=(int)XtNumber(marks);c.symbol++)
    for(size=1;size<=37;size++) for(clip=0;clip<4;clip++) {
        int s=size>24?24:size,left,top,x,y,w,h,n=0;
        c.width=size+(clip==2?8:0);c.height=size+(clip==3?6:0);
        left=(c.width-s)/2;top=(c.height-s)/2;
        x=clip&1?size/2:0;y=clip&2?size/3:0;
        w=c.width-x;h=c.height-y;
        memset(surface,99,sizeof(surface));calls=0;
        assert(paint_at251(1,&c,&target,x,y,w,h,2,3,&cache));
        for(j=0;j<48;j++) for(i=0;i<48;i++) {
            int u=i-2+x-left,v=j-3+y-top,expected=99;
            if(i>=2 && j>=3 && i<2+w && j<3+h) {
                int bit=u>=0 && v>=0 && u<s && v<s &&
                    (marks[c.symbol-1][v*12/s] & (1U<<(u*12/s)));
                expected=bit?7:3;n+=bit;
            }
            if(surface[j][i]!=expected) {fprintf(stderr,"id=%d size=%d clip=%d i=%d j=%d got=%d expected=%d\n",c.symbol,size,clip,i,j,surface[j][i],expected);abort();}
        }
        assert(calls==(n+191)/192);
        total++;
    }
    assert(total && !queries && gcs==1);
    end_paint251(&cache);
    c.width=c.height=12;c.symbol=0;
    text_width=9;text_height=18;
    for(fail=5;fail>=0;fail--) {
        Pixmap p;
        begin_paint251(&cache);
        p=render_icon251(NULL,&c,1,&target,&cache);
        assert(!!p==!fail && pixmaps==!!p && !strings && begins==ends);
        if(p) {
            assert(surface[2][0]==3 && surface[3][0]==0 && surface[14][11]==22);
            XFreePixmap(NULL,p);
            text_height=8;
            assert(render_icon251(NULL,&c,1,&target,&cache));
            assert(surface[0][0]==0 && surface[11][11]==22 && draws==2);
            XFreePixmap(NULL,1);
            text_width=0;
            assert(render_icon251(NULL,&c,1,&target,&cache));
            XFreePixmap(NULL,1);
            assert(render_icon251(NULL,&c,0,&target,&cache));
            XFreePixmap(NULL,1);
            assert(queries==2 && draws==2 && gcs==1 && images==1);
        }
        end_paint251(&cache);
        assert(!strings && !pixmaps && !gcs && !images && begins==ends);
    }
    selection_colors(&target);
    return 0;
}
"""
with tempfile.TemporaryDirectory() as temp:
    exe = Path(temp) / "paint"
    subprocess.run(["clang", "-std=gnu89", "-Wall", "-Werror",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-I", root, "-x", "c", "-", "-o", exe], input=source,
                   text=True, check=True)
    subprocess.run([exe], check=True)
print("Native masks, partial paints, caption layout, batch lifetime and failure cleanup passed")

# Exercise the same helpers used by the adapter before mounting, while
# mounted, on clear, and after failure. No Xt canvas is attached to an image.
model = (root/'owned251.hxx').read_text()
adapter = (root/'image-owned251.inc').read_text()
assert 'p.kind=n.type==u"GtkImage"?LABEL251:CANVAS251;' in model
assert 'if(!p->prepareImage251()) return reject251("image",p);' in model
reject = model.split('bool reject251(',1)[1].split('bool prepare()',1)[0]
assert 'return false;' in reject and reject.count('return ') == 1
code = r"""
#include <cassert>
struct Asset {
    bool empty=true;
    bool isEmpty() const {return empty;}
    bool IsEmpty() const {return empty;}
};
struct Surface {
    Asset name,bitmap;
    int callbacks=0;
    bool prepare(int size) {++callbacks;return size>0;}
};
enum {ICON251};
struct Part {
    Surface* surface;
    struct {int* icon=nullptr; bool handle=false;} ops;
    bool dirtyState=false;
    int layout=16,uploads=0;
    bool accepted=true;
    int id=0;
    bool operate(int op) {assert(op==ICON251);++uploads;return accepted;}
""" + model[model.index('    bool prepareImage251()'):model.index('    Part251* frameTitle')] + r"""
};
void fail251(int,int,const char*) {throw 1;}
struct Adapter {
    Part& part;
    struct Model {int file;};
    Model* model;
""" + adapter[:adapter.index('void set_from_icon_name')] + r"""
};
int main() {
    Surface image;
    Part p{&image};
    Adapter::Model model{};
    Adapter a{p,&model};
    a.refreshImage251();
    assert(p.dirtyState && !p.uploads && !image.callbacks);
    assert(p.prepareImage251() && !p.ops.icon);
    image.name.empty=false;
    assert(p.prepareImage251() && p.ops.icon==&image.callbacks);
    p.ops.handle=true;
    image.name.empty=true;
    image.bitmap.empty=false;
    a.refreshImage251();
    assert(p.uploads==1 && p.ops.icon==&image.callbacks);
    image.bitmap.empty=true;
    a.refreshImage251();
    assert(p.uploads==2 && !p.ops.icon && image.callbacks==2);
    image.name.empty=false;
    p.layout=-1;
    try {a.refreshImage251();assert(false);} catch(int) {}
    assert(p.uploads==2 && !p.ops.icon);
    p.layout=32;
    p.accepted=false;
    try {a.refreshImage251();assert(false);} catch(int) {}
    assert(p.uploads==3);
}
"""
with tempfile.TemporaryDirectory() as temp:
    exe = Path(temp)/'labels'
    subprocess.run(['c++','-std=c++20','-Wall','-Werror','-x','c++','-','-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
