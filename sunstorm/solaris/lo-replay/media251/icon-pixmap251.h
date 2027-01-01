#include <X11/Xutil.h>
#include <stdlib.h>
#include "icons251.h"
struct tool_palette251 {
    struct tool_palette251 *next;
    Screen *screen;
    Colormap map;
    unsigned long pixels[16];
    unsigned owners;
    unsigned short held;
    Pixmap icons[sizeof(bits251)/sizeof(bits251[0])];
};
static struct tool_palette251 *palettes251;
/* Match the 8-bit canvas convention, including lowest-index ties. */
static unsigned char nearest_color251(const XColor *colors,int n,int r,int g,int b) {
    int k,best=200000;
    unsigned char index=0;
    for(k=0;k<n;k++) {
        /* Squared distances only increase. Ties retain the first
           pixel, so stop evaluating a candidate as soon as it loses. */
        int d=r-(colors[k].red>>8);
        int score=d*d;
        if(score>=best) continue;
        d=g-(colors[k].green>>8);
        score+=d*d;
        if(score>=best) continue;
        d=b-(colors[k].blue>>8);
        score+=d*d;
        if(score<best) {best=score;index=(unsigned char)k;if(!score) break;}
    }
    return index;
}
static void free_inks251(struct tool_palette251 *p) {
    unsigned long refs[15];
    int i,count=0;
    for(i=1;i<=15;i++)
        if(p->held & (1u<<i)) refs[count++]=p->pixels[i];
    if(count) XFreeColors(display,p->map,refs,count,0);
}
static int match_icons251(struct tool_palette251 *p) {
    XColor colors[256];
    int i,n=DefaultVisualOfScreen(p->screen)->map_entries;
    if(n<1 || n>256 || p->pixels[0]>=(unsigned)n) return 0;
    for(i=0;i<n;i++) colors[i].pixel=i;
    if(!XQueryColors(display,p->map,colors,n)) return 0;
    /* A query includes unowned cells and other clients' writable cells.
       Retain each selected RGB through XAllocColor, using only its returned
       pixel. A full map can still share matching read-only colors. */
    for(i=0;i<n;i++) colors[i].flags=0;
    for(i=1;i<=15;i++) {
        const unsigned char *rgb=rgb251[i-1];
        for(;;) {
            int k,j;
            XColor c;
            if(!n) return 0;
            k=nearest_color251(colors,n,rgb[0],rgb[1],rgb[2]);
            c=colors[k];
            if(c.flags) {
                p->pixels[i]=p->pixels[(unsigned char)c.flags];
                break;
            }
            if(XAllocColor(display,p->map,&c)) {
                p->pixels[i]=c.pixel;
                p->held|=1u<<i;
                colors[k].flags=(char)i;
                break;
            }
            /* Discard this unavailable RGB for all remaining icons.
               Preserve ascending pixel order for equal distances. */
            c=colors[k];
            for(j=k+1;j<n;j++)
                if(colors[j].red!=c.red || colors[j].green!=c.green || colors[j].blue!=c.blue)
                    colors[k++]=colors[j];
            n=k;
        }
    }
    return 1;
}
static struct tool_palette251 *acquire_palette251(Widget parent) {
    Screen *screen=XtScreen(parent);
    Colormap map;
    Pixel bg;
    struct tool_palette251 *p;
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
    if(!match_icons251(p)) {free_inks251(p);free(p);return NULL;}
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
            free_inks251(p);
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
static Pixmap upload_icon251(struct tool_palette251 *p,const unsigned char *packed) {
    Screen *screen=p->screen;
    unsigned long *pixels=p->pixels;
    Pixmap pix;
    int i;
    if(!start_icons251(screen)) return None;
    for(i=0;i<16;i++) {
        int j;
        unsigned char *row=(unsigned char *)toolImage251->data+i*toolImage251->bytes_per_line;
        for(j=0;j<8;j++) {
            unsigned int pair=packed[8*i+j];
            row[2*j]=pixels[pair>>4];
            row[2*j+1]=pixels[pair&15];
        }
    }
    pix=XCreatePixmap(display,RootWindowOfScreen(screen),16,16,DefaultDepthOfScreen(screen));
    if(!pix) return None;
    XPutImage(display,pix,toolGC251,toolImage251,0,0,0,0,16,16);
    return pix;
}
static Pixmap icon251(struct tool_palette251 *p,int id) {
    if(id<0 || (unsigned)id>=sizeof(bits251)/sizeof(bits251[0])) return None;
    if(!p->icons[id]) p->icons[id]=upload_icon251(p,bits251[id]);
    return p->icons[id];
}
