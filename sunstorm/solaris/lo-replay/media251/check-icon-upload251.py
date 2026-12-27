"""Check every generated toolbar icon against scalar nibble expansion."""
from pathlib import Path
import subprocess
import sys
import tempfile

header = Path(__file__).with_name('icon-pixmap251.h').read_text()
panel = Path(__file__).with_name('native-panel.c').read_text()
callbacks = panel[panel.index('extern void native_command251'):panel.index('int native_place(')]
code = r'''
#include <assert.h>
#include <stdlib.h>
#include <string.h>
#include "icons251.h"
typedef unsigned long Pixmap;
typedef void *GC;
typedef void *Widget;
typedef int Screen;
typedef struct { unsigned short red,green,blue; int flags; unsigned long pixel; } XColor;
typedef struct { char *data; int bytes_per_line, bits_per_pixel; } XImage;
static int display, images, contexts, uploads, fail, next;
typedef unsigned long Pixel;
typedef unsigned long Colormap;
static Screen mock_screen,second_screen;
static Screen *screen_value=&mock_screen;
static Pixel background=191;
static Colormap cmap=1;
static int freed,colors,deny;
static unsigned long allocated[3];
static int alloc_color(Colormap map,XColor *c) {
    if(deny && deny==next+1) return 0;
    c->pixel=(next++%15+1)*11;
    ++colors;
    ++allocated[map];
    return 1;
}
static void free_colors(Colormap map,unsigned long *pixels,int n) {
    int i;
    assert(allocated[map]>=(unsigned)n);
    for(i=0;i<n;i++) assert(pixels[i]==(unsigned long)(11*(i+1)));
    colors-=n;
    allocated[map]-=n;
}
#define None 0
#define XtScreen(w) screen_value
#define XtVaGetValues(w,k,p,k2,m,end) (*(p)=background,*(m)=cmap)
#define DoRed 1
#define DoGreen 2
#define DoBlue 4
#define XAllocColor(d,m,c) alloc_color(m,c)
#define XFreeColors(d,m,p,n,x) free_colors(m,p,n)
#define XFreePixmap(d,p) (++freed)
#define WhitePixelOfScreen(s) 1
#define BlackPixelOfScreen(s) 0
#define RootWindowOfScreen(s) 1
#define DefaultDepthOfScreen(s) 8
#define XCreatePixmap(d,r,w,h,b) (100+uploads)
#define XCreateImage(d,v,b,f,x,p,w,h,a,l) make_image()
#define XCreateGC(d,r,v,p) (fail==2 ? NULL : (++contexts,(GC)&display))
#define XFreeGC(d,g) (--contexts)
#define XDestroyImage(i) do { free((i)->data);free(i);--images; } while(0)
#define XPutImage(d,p,g,i,x,y,a,b,w,h) check_image(i,id)
static XImage *make_image(void) {
    XImage *i;
    if(fail==1)return NULL;
    i=calloc(1,sizeof(*i)); ++images;
    i->bytes_per_line=20; i->bits_per_pixel=fail==3?16:8;
    return i;
}
static void check_image(XImage *image,int id);
''' + header[header.index('struct tool_palette251 {'):] + r'''
static void check_image(XImage *image,int id) {
    int i;
    assert(images==1 && contexts==1);
    for(i=0;i<256;++i) {
        unsigned packed=bits251[id][i/2];
        unsigned index=(i%2)?packed%16:packed/16;
        assert((unsigned char)image->data[i/16*20+i%16]==(index?index*11:background));
    }
    ++uploads;
}
#undef XtVaGetValues
typedef void *XtPointer;
typedef char *XmString;
typedef void (*action)(Widget,XtPointer,XtPointer);
struct node { Widget parent; XtPointer state, closure; action callback; };
static struct node gadget;
static int released,called;
#define XtParent(w) (((struct node*)(w))->parent)
#define XtVaGetValues(w,k,p,end) (*(p)=((struct node*)(w))->state)
#define XtVaSetValues(w,k,p,end) (((struct node*)(w))->state=(p))
#define XtAddCallback(w,k,fn,ptr) do { ((struct node*)(w))->callback=fn; ((struct node*)(w))->closure=ptr; } while(0)
#define XtCalloc calloc
#define XtFree free
#define XtVaCreateWidget(n,c,p,...) (gadget.parent=(p),&gadget)
#define XmStringCreateLocalized(s) (s)
#define XmStringFree(s) ((void)(s))
void native_release_tools251(void *ptr) {
    assert(ptr==&called);
    ++released;
}
void native_command251(void *ptr,const char *cmd) {
    struct node *parent=gadget.parent;
    assert(ptr==&called && !strcmp(cmd,".uno:Save"));
    ++called;
    parent->callback(parent,parent->closure,NULL);
}
''' + callbacks + r'''
static void check_toolbar(void) {
    struct node parent={0};
    void *handle;
    next=0;
    deny=3;
    assert(!native_tools251(&parent,&called));
    parent.callback(&parent,parent.closure,NULL);
    assert(released==1 && !palettes251 && !colors);
    deny=next=0;
    handle=native_tools251(&parent,&called);
    assert(handle && handle==parent.state);
    assert(!native_tool(handle,"Invalid",0,-1,".uno:Invalid"));
    assert(native_tool(handle,"Save",1,0,".uno:Save"));
    finish_icons251();
    gadget.callback(&gadget,gadget.closure,NULL);
    assert(called==1 && released==2 && !palettes251 && !colors);
}
int main(void) {
    int n=sizeof(bits251)/sizeof(bits251[0]),i;
    struct tool_palette251 *p,*q,*r,*s,*t;
    for(deny=1;deny<=15;++deny) {
        next=0;
        assert(!acquire_palette251(NULL) && !colors && !palettes251);
    }
    deny=next=0;
    p=acquire_palette251(NULL);
    q=acquire_palette251(NULL);
    assert(p && p==q && colors==15);
    assert(!icon251(p,-1) && !icon251(p,n));
    for(fail=1;fail<=3;++fail) {
        assert(!icon251(p,0));
        assert(!images && !contexts && !uploads);
    }
    fail=0;
    for(i=0;i<n;++i) assert(icon251(p,i)==(unsigned long)(100+i));
    assert(images==1 && contexts==1 && uploads==n);
    finish_icons251();
    release_palette251(p);
    assert(!freed && colors==15);
    for(i=0;i<n;++i) assert(icon251(q,i)==(unsigned long)(100+i));
    assert(!images && !contexts && uploads==n);
    background=192;
    r=acquire_palette251(NULL);
    assert(r!=q && icon251(r,0));
    cmap=2;
    s=acquire_palette251(NULL);
    assert(s!=r && icon251(s,0));
    screen_value=&second_screen;
    t=acquire_palette251(NULL);
    assert(t!=s && icon251(t,0) && colors==60);
    finish_icons251();
    release_palette251(s);
    release_palette251(q);
    release_palette251(t);
    release_palette251(r);
    assert(!palettes251 && !colors && freed==n+3);
    assert(!images && !contexts);
    p=acquire_palette251(NULL);
    assert(icon251(p,0));
    finish_icons251();
    detach_palettes251();
    colors=allocated[2]=0;
    q=acquire_palette251(NULL);
    assert(p!=q && icon251(q,0));
    release_palette251(p);
    assert(freed==n+3 && colors==15);
    finish_icons251();
    release_palette251(q);
    assert(!palettes251 && !colors && freed==n+4);
    check_toolbar();
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'probe'
    subprocess.run(['cc','-std=gnu89','-Werror','-fsanitize=address,undefined','-I'+sys.argv[1],'-x','c','-','-o',binary],
                   input=code,text=True,check=True)
    subprocess.run([binary],check=True)
