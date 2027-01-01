"""Check every generated toolbar icon against scalar nibble expansion."""
from pathlib import Path
import subprocess
import sys
import tempfile

header = Path(__file__).with_name('icon-pixmap251.h').read_text()
panel = Path(__file__).with_name('native-panel.c').read_text()
callbacks = (panel[panel.index('void native_tool_state251('):panel.index('struct toolbar_layout251 {')] +
             panel[panel.index('extern void native_command251'):panel.index('int native_entry251(')-len('extern __attribute__((visibility("hidden")))\n')])
code = r'''
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "icons251.h"
typedef unsigned long Pixmap;
typedef void *GC;
typedef void *Widget;
typedef int Screen;
typedef struct { unsigned short red,green,blue; int flags; unsigned long pixel; } XColor;
typedef struct { char *data; int bytes_per_line, bits_per_pixel; } XImage;
static int display, images, contexts, uploads, fail, queries;
typedef unsigned long Pixel;
typedef unsigned long Colormap;
static Screen mock_screen,second_screen;
static Screen *screen_value=&mock_screen;
static Pixel background=191;
static Colormap cmap=1;
static int freed,deny,requests,full,live,release_batches;
static int pins[3][256];
static int hold_color(Colormap map,XColor *c) {
    ++requests;
    assert(map==cmap && c->pixel<256);
    if(full==2 || (full==1 && c->pixel!=77)) return 0;
    if(full==1) c->pixel=197; /* server can return a different pixel */
    ++pins[map][c->pixel];
    ++live;
    return 1;
}
static void drop_colors(Colormap map,unsigned long *pixels,int count) {
    int i;
    assert(count>0 && count<=15);
    ++release_batches;
    for(i=0;i<count;++i) {
        assert(pixels[i]<256 && pins[map][pixels[i]]>0);
        --pins[map][pixels[i]];
        --live;
    }
}
#define XAllocColor(d,m,c) hold_color(m,c)
#define XFreeColors(d,m,p,n,mask) drop_colors(m,p,n)
static struct { int map_entries; } visual={256};
static int query_colors(Colormap map,XColor *c,int n) {
    int i;
    ++queries;
    assert(map==cmap && n==256);
    if(deny) return 0;
    for(i=0;i<n;++i) {
        assert(c[i].pixel==(unsigned long)i);
        c[i].red=c[i].green=c[i].blue=0;
    }
    for(i=0;i<15;++i) {
        XColor *entry=c+11*(i+1);
        entry->red=rgb251[i][0]*257;
        entry->green=rgb251[i][1]*257;
        entry->blue=rgb251[i][2]*257;
    }
    return 1;
}
#define None 0
#define XtScreen(w) screen_value
#define XtVaGetValues(w,k,p,k2,m,end) (*(p)=background,*(m)=cmap)
#define DefaultVisualOfScreen(s) (&visual)
#define XQueryColors(d,m,c,n) query_colors(m,c,n)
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
#define XPutImage(d,p,g,i,x,y,a,b,w,h) check_image(i,packed)
static XImage *make_image(void) {
    XImage *i;
    if(fail==1)return NULL;
    i=calloc(1,sizeof(*i)); ++images;
    i->bytes_per_line=20; i->bits_per_pixel=fail==3?16:8;
    return i;
}
static void check_image(XImage *image,const unsigned char *bits);
''' + header[header.index('struct tool_palette251 {'):] + r'''
static void check_image(XImage *image,const unsigned char *bits) {
    int i;
    assert(images==1 && contexts==1);
    for(i=0;i<256;++i) {
        unsigned packed=bits[i/2];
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
static const char *expected;
#define XtParent(w) (((struct node*)(w))->parent)
typedef unsigned char Boolean;
#define XtVaGetValues(w,k,p,end) get_##k(w,p)
#define get_XmNuserData(w,p) (*(p)=((struct node*)(w))->state)
#define get_XmNsensitive(w,p) (*(p)=sensitive)
static int is_toggle,selected,sensitive=1,notifications,shadow=1;
#define XtVaSetValues(w,k,...) set_##k(w,__VA_ARGS__)
#define set_XmNuserData(w,p,end) (((struct node*)(w))->state=(p))
#define set_XmNsensitive(w,p,k,v,end) do {sensitive=(p);shadow=(v);} while(0)
#define set_XmNindicatorOn(w,...) ((void)0)
static int parent_enabled=1;
#define XtIsSensitive(w) (parent_enabled && ((w)!=&gadget || sensitive))
#define True 1
#define XmIsToggleButtonGadget(w) is_toggle
#define XmToggleButtonGadgetGetState(w) selected
#define XmToggleButtonGadgetSetState(w,s,n) (notifications+=(n),selected=(s))
#define False 0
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
void native_command251(void *ptr,const char *cmd,void *anchor) {
    assert(anchor==&gadget);
    struct node *parent=gadget.parent;
    assert(ptr==&called && !strcmp(cmd,expected));
    ++called;
    parent->callback(parent,parent->closure,NULL);
}
struct toolbar251;
static int search_tool251(struct toolbar251 *t,const char *command,XtPointer data) { return 0; }
''' + callbacks + r'''
static void check_toolbar(void) {
    struct node parent={0};
    void *handle;
    deny=1;
    assert(!native_tools251(&parent,&called));
    parent.callback(&parent,parent.closure,NULL);
    assert(released==1 && !palettes251);
    deny=0;
    handle=native_tools251(&parent,&called);
    assert(handle && handle==parent.state);
    assert(!native_tool(handle,"Invalid",0,-1,".uno:Invalid",0));
    expected=".uno:Save";
    gadget.parent=&parent;
    parent_enabled=0;
    native_tool_state251(&gadget,0,0);
    parent_enabled=1;
    assert(!XtIsSensitive(&gadget) && !shadow);
    native_tool_state251(&gadget,1,0);
    assert(XtIsSensitive(&gadget) && shadow);
    native_tool_state251(&gadget,0,0);
    assert(!sensitive && !selected && !shadow);
    native_tool_state251(&gadget,1,0);
    assert(sensitive && !notifications && shadow==1);
    assert(native_tool(handle,"Save",1,0,".uno:Save",0));
    finish_icons251();
    gadget.callback(&gadget,gadget.closure,NULL);
    assert(called==1 && released==2 && !palettes251);
    {
        int before=uploads,prior=freed;
        void *mainbar=native_tools251(&parent,&called);
        struct node extra={0};
        void *bar=native_tools251(&extra,&called);
        assert(mainbar && bar && palettes251->owners==2);
        assert(!native_extra_tool251(bar,"Invalid",0,NULL,".uno:Invalid",0));
        assert(native_extra_tool251(bar,"A",2,bits251[1],".uno:A",0));
        assert(native_extra_tool251(bar,"A",0,bits251[1],".uno:A",0));
        assert(native_extra_tool251(bar,"B",1,bits251[2],".uno:B",0));
        finish_icons251();
        assert(uploads==before+2);
        extra.callback(&extra,extra.closure,NULL);
        assert(freed==prior+2 && palettes251->owners==1 && live==15);
        assert(native_extra_tool251(mainbar,"C",1,bits251[3],".uno:C",0));
        finish_icons251();
        detach_palettes251();
        parent.callback(&parent,parent.closure,NULL);
        assert(freed==prior+2 && !palettes251);
        /* Simulate the server reclaiming pins on disconnect. */
        memset(pins,0,sizeof(pins));
        live=0;
    }
}
#ifdef FULL_TOOLBARS
#define nullptr NULL
typedef struct Tool251 Tool251;
#include <toolbar251.hxx>
#undef nullptr
static void check_commands(const struct Tool251 *tool) {
    for(;tool->command;++tool) {
        struct node parent={0};
        int before=called,prior=released;
        void *handle=native_tools251(&parent,&called);
        expected=tool->command;
        is_toggle=!strcmp(expected,".uno:Bold") || !strcmp(expected,".uno:Italic");
        selected=0;
        assert(handle && native_tool(handle,tool->label,tool->boundary,tool->icon,tool->command,is_toggle));
        finish_icons251();
        native_tool_state251(&gadget,0,1);
        assert(!sensitive && selected==is_toggle && !notifications);
        native_tool_state251(&gadget,1,0);
        assert(sensitive && !selected && !notifications);
        selected=is_toggle; /* Xt pre-toggles before dispatch. */
        /* Dispatch destroys the toolbar, as can happen during a real callback. */
        gadget.callback(&gadget,gadget.closure,NULL);
        assert(!selected);
        assert(called==before+1 && released==prior+1 && !palettes251 && !live);
    }
}
#endif
static void check_distances(void) {
    int r,g,b,i;
    XColor palette[256];
    for(i=0;i<256;i++) {
        palette[i].red=((i*31)&255)*257;
        palette[i].green=((i*47)&255)*257;
        palette[i].blue=((i*61)&255)*257;
    }
    palette[245]=palette[1];
    for(r=0;r<=255;r+=15) for(g=0;g<=255;g+=15) for(b=0;b<=255;b+=15) {
        int best=200000,winner=-1;
        for(i=0;i<256;i++) {
            int dr=r-(palette[i].red>>8),dg=g-(palette[i].green>>8),db=b-(palette[i].blue>>8);
            int distance=dr*dr+dg*dg+db*db;
            if(distance<best) {best=distance;winner=i;}
        }
        assert(nearest_color251(palette,256,r,g,b)==winner);
    }
}
int main(void) {
    int n=sizeof(bits251)/sizeof(bits251[0]),i;
    struct tool_palette251 *p,*q,*r,*s,*t;
    XColor sample[3]={{0,0,0,0,0},{65535,65535,65535,0,1},{0,0,0,0,2}};
    check_distances();
    assert(nearest_color251(sample,3,9,10,11)==0);
    assert(nearest_color251(sample,3,190,198,199)==1);
    assert(nearest_color251(sample,3,0,0,0)==0);
    visual.map_entries=257;
    assert(!acquire_palette251(NULL));
    visual.map_entries=191;
    assert(!acquire_palette251(NULL) && !queries);
    visual.map_entries=256;
    p=acquire_palette251(NULL);
    q=acquire_palette251(NULL);
    assert(p && p==q && queries==1 && live==15 && requests==15);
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
    assert(!freed && queries==1 && live==15 && !release_batches);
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
    assert(t!=s && icon251(t,0) && queries==4);
    finish_icons251();
    release_palette251(s);
    release_palette251(q);
    release_palette251(t);
    release_palette251(r);
    assert(!palettes251 && freed==n+3 && live==0 && release_batches==4);
    assert(!images && !contexts);
    p=acquire_palette251(NULL);
    assert(icon251(p,0));
    finish_icons251();
    detach_palettes251();
    /* XtCloseDisplay reclaims every old reference before the next display. */
    assert(live==15);
    memset(pins,0,sizeof(pins));
    live=0;
    q=acquire_palette251(NULL);
    assert(p!=q && icon251(q,0));
    release_palette251(p);
    assert(freed==n+3 && queries==6);
    finish_icons251();
    release_palette251(q);
    assert(!palettes251 && freed==n+4);
    check_toolbar();
    assert(!live && !palettes251);
#ifdef FULL_TOOLBARS
    check_commands(swriterTools);
    check_commands(scalcTools);
    check_commands(sdrawTools);
    printf("native toolbar callbacks: %d\n",called-1);
#endif
    /* One shareable cell on an otherwise writable map. The server may
       move the selected RGB, and the reference must be shared. */
    full=1;
    requests=0;
    p=acquire_palette251(NULL);
    assert(p && live==1 && requests<=16);
    for(i=1;i<=15;i++) assert(p->pixels[i]==197);
    release_palette251(p);
    assert(!live && !palettes251);
    full=2;
    requests=0;
    assert(!acquire_palette251(NULL));
    assert(requests==16 && !live && !palettes251);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'probe'
    flags = ['-DFULL_TOOLBARS'] if sys.argv[2:] == ['--all-tools'] else []
    if sys.argv[2:] and not flags:
        raise ValueError(sys.argv[2:])
    subprocess.run(['cc',*flags,'-std=gnu99' if flags else '-std=gnu89','-Werror','-fsanitize=address,undefined','-I'+sys.argv[1],'-x','c','-','-o',binary],
                   input=code,text=True,check=True)
    subprocess.run([binary],check=True)
