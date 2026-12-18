#include <X11/Xutil.h>
#include <stdlib.h>
#include "icons251.h"
static Pixmap icons[sizeof(bits251)/sizeof(bits251[0])];
static unsigned long pixels[16];
static int initialized;
static Pixmap icon251(Widget parent,int id) {
    Screen *screen=XtScreen(parent);
    XImage *image;
    GC gc;
    int i;
    if(id<0 || (unsigned)id>=sizeof(icons)/sizeof(icons[0])) return None;
    if(icons[id]) return icons[id];
    if(!initialized) {
        XtVaGetValues(parent,XmNbackground,&pixels[0],NULL);
        for(i=0;i<15;i++) {
            XColor c;
            c.red=rgb251[i][0]*257; c.green=rgb251[i][1]*257; c.blue=rgb251[i][2]*257;
            c.flags=DoRed|DoGreen|DoBlue;
            pixels[i+1]=XAllocColor(display,DefaultColormapOfScreen(screen),&c)
                ? c.pixel : ((int)c.red+c.green+c.blue>98304 ? WhitePixelOfScreen(screen) : BlackPixelOfScreen(screen));
        }
        initialized=1;
    }
    image=XCreateImage(display,DefaultVisualOfScreen(screen),DefaultDepthOfScreen(screen),
                       ZPixmap,0,NULL,16,16,32,0);
    if(!image) return None;
    image->data=calloc(16,image->bytes_per_line);
    if(!image->data) { XDestroyImage(image); return None; }
    for(i=0;i<256;i++) {
        int packed=bits251[id][i/2];
        XPutPixel(image,i%16,i/16,pixels[(i&1)?packed&15:packed>>4]);
    }
    icons[id]=XCreatePixmap(display,RootWindowOfScreen(screen),16,16,DefaultDepthOfScreen(screen));
    gc=XCreateGC(display,icons[id],0,NULL);
    XPutImage(display,icons[id],gc,image,0,0,0,0,16,16);
    XFreeGC(display,gc);
    XDestroyImage(image);
    return icons[id];
}
