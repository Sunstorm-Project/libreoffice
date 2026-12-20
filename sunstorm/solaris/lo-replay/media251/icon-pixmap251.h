#include <X11/Xutil.h>
#include <stdlib.h>
#include "icons251.h"
static Pixmap icons[sizeof(bits251)/sizeof(bits251[0])];
static unsigned long pixels[16];
static int initialized;
/* One upload batch covers the horizontal bars and Draw strip. Only
   the resulting pixmaps survive placement. */
static XImage *toolImage251;
static GC toolGC251;
static Screen *toolScreen251;
static void finish_icons251(void) {
    if(toolGC251) XFreeGC(display,toolGC251);
    if(toolImage251) XDestroyImage(toolImage251);
    toolGC251=NULL;
    toolImage251=NULL;
    toolScreen251=NULL;
}
static int start_icons251(Screen *screen) {
    if(toolScreen251==screen) return 1;
    finish_icons251();
    toolImage251=XCreateImage(display,DefaultVisualOfScreen(screen),DefaultDepthOfScreen(screen),
                              ZPixmap,0,NULL,16,16,32,0);
    if(!toolImage251) return 0;
    if(toolImage251->bits_per_pixel!=8 || toolImage251->bytes_per_line<16) {
        finish_icons251();
        return 0;
    }
    toolImage251->data=calloc(16,toolImage251->bytes_per_line);
    if(toolImage251->data)
        toolGC251=XCreateGC(display,RootWindowOfScreen(screen),0,NULL);
    if(!toolGC251) {
        finish_icons251();
        return 0;
    }
    toolScreen251=screen;
    return 1;
}
static Pixmap icon251(Widget parent,int id) {
    Screen *screen=XtScreen(parent);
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
    if(!start_icons251(screen)) return None;
    for(i=0;i<16;i++) {
        int j;
        unsigned char *row=(unsigned char *)toolImage251->data+i*toolImage251->bytes_per_line;
        for(j=0;j<8;j++) {
            unsigned int pair=bits251[id][8*i+j];
            row[2*j]=pixels[pair>>4];
            row[2*j+1]=pixels[pair&15];
        }
    }
    icons[id]=XCreatePixmap(display,RootWindowOfScreen(screen),16,16,DefaultDepthOfScreen(screen));
    XPutImage(display,icons[id],toolGC251,toolImage251,0,0,0,0,16,16);
    return icons[id];
}
