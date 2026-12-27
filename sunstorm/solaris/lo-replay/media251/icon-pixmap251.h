#include <X11/Xutil.h>
#include <stdlib.h>
#include "icons251.h"
struct tool_palette251 {
    struct tool_palette251 *next;
    Screen *screen;
    Colormap map;
    unsigned long pixels[16];
    unsigned owners;
    Pixmap icons[sizeof(bits251)/sizeof(bits251[0])];
};
static struct tool_palette251 *palettes251;
static struct tool_palette251 *acquire_palette251(Widget parent) {
    Screen *screen=XtScreen(parent);
    Colormap map;
    Pixel bg;
    struct tool_palette251 *p;
    int i;
    if(DefaultDepthOfScreen(screen)!=8) return NULL;
    XtVaGetValues(parent,XmNbackground,&bg,XmNcolormap,&map,NULL);
    for(p=palettes251;p;p=p->next)
        if(p->screen==screen && p->map==map && p->pixels[0]==bg) {
            ++p->owners;
            return p;
        }
    p=calloc(1,sizeof(*p));
    if(!p) return NULL;
    p->screen=screen;
    p->map=map;
    p->pixels[0]=bg;
    for(i=0;i<15;i++) {
        XColor c;
        c.red=rgb251[i][0]*257; c.green=rgb251[i][1]*257; c.blue=rgb251[i][2]*257;
        c.flags=DoRed|DoGreen|DoBlue;
        if(!XAllocColor(display,map,&c)) {
            if(i) XFreeColors(display,map,p->pixels+1,i,0);
            free(p);
            return NULL;
        }
        p->pixels[i+1]=c.pixel;
    }
    p->owners=1;
    p->next=palettes251;
    palettes251=p;
    return p;
}
static void release_palette251(struct tool_palette251 *p) {
    struct tool_palette251 **link;
    unsigned i;
    if(!p || --p->owners) return;
    for(link=&palettes251;*link;link=&(*link)->next)
        if(*link==p) {
            *link=p->next;
            for(i=0;i<sizeof(p->icons)/sizeof(p->icons[0]);i++)
                if(p->icons[i]) XFreePixmap(display,p->icons[i]);
            XFreeColors(display,p->map,p->pixels+1,15,0);
            break;
        }
    free(p);
}
/* Xt may defer widget destruction until a dispatch returns. Once the
   connection closes, its XIDs must never be freed on a new display. */
static void detach_palettes251(void) {
    palettes251=NULL;
}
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
static Pixmap icon251(struct tool_palette251 *p,int id) {
    Screen *screen=p->screen;
    unsigned long *pixels=p->pixels;
    Pixmap *icons=p->icons;
    int i;
    if(id<0 || (unsigned)id>=sizeof(bits251)/sizeof(bits251[0])) return None;
    if(icons[id]) return icons[id];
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
    if(!icons[id]) return None;
    XPutImage(display,icons[id],toolGC251,toolImage251,0,0,0,0,16,16);
    return icons[id];
}
