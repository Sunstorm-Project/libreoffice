/* SPDX-License-Identifier: MPL-2.0 */
/* Run on an isolated 8-bit display. Use a second client like dtwm. */
#include <X11/Intrinsic.h>
#include <X11/Xutil.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
static Display *display;
#include "native-cde-icon251.inc"
int main(void) {
    Display *wm=XOpenDisplay(NULL);
    display=XOpenDisplay(NULL);
    assert(wm && display && DefaultDepth(wm,DefaultScreen(wm))==8);
    Window w=XCreateSimpleWindow(wm,DefaultRootWindow(wm),0,0,80,80,0,0,0);
    XWMHints initial={0};
    initial.flags=InputHint|WindowGroupHint;
    initial.input=True;
    initial.window_group=w;
    XSetWMHints(wm,w,&initial);
    XSync(wm,False);
    char **apps[]={LoWriter_m,LoCalc_m,LoDraw_m};
    for(unsigned i=0;i<6;i++) {
        unsigned app=i%3;
        assert(native_cde_icon251(w,app));
        XSync(display,False);
        XWMHints *h=XGetWMHints(wm,w);
        assert(h && h->flags==(initial.flags|IconPixmapHint|IconMaskHint));
        assert(h->input && h->window_group==w);
        XImage *image=XGetImage(wm,h->icon_pixmap,0,0,32,32,AllPlanes,ZPixmap);
        XImage *mask=XGetImage(wm,h->icon_mask,0,0,32,32,AllPlanes,ZPixmap);
        assert(image && mask && image->depth==8 && mask->depth==1);
        char **rows=apps[app];
        unsigned n;
        assert(sscanf(rows[0],"32 32 %u",&n)==1);
        for(unsigned y=0;y<32;y++) for(unsigned x=0;x<32;x++) {
            char c=rows[n+1+y][x];
            assert(XGetPixel(mask,x,y)==(c!=' '));
            if(c==' ') continue;
            unsigned j=1;
            while(j<=n && rows[j][0]!=c) ++j;
            assert(j<=n);
            XColor expected,actual;
            Colormap map=DefaultColormap(wm,DefaultScreen(wm));
            assert(XParseColor(wm,map,rows[j]+4,&expected));
            actual.pixel=XGetPixel(image,x,y);
            XQueryColor(wm,map,&actual);
            assert((actual.red>>8)==(expected.red>>8) && (actual.green>>8)==(expected.green>>8)
                   && (actual.blue>>8)==(expected.blue>>8));
        }
        XDestroyImage(image);
        XDestroyImage(mask);
        XFree(h);
    }
    XCloseDisplay(display);
    XCloseDisplay(wm);
    puts("Three CDE pixmaps and masks verified twice with original WM hints preserved");
}
