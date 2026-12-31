/* SPDX-License-Identifier: MPL-2.0 */
/* dtwm uses ICCCM pixmaps. Keep the three pairs alive on the Xt connection
   even when a toolbar is destroyed or a window is temporarily unmapped. */
#include "cde251/LoWriter.m.pm"
#include "cde251/LoCalc.m.pm"
#include "cde251/LoDraw.m.pm"
static struct cde_icon251 {
    Pixmap image,mask;
} cde_icons251[3];

static int make_cde_icon251(struct cde_icon251 *icon, char **xpm) {
    unsigned n,x,y,i;
    unsigned char bits[128]={0};
    unsigned long pixels[256]={0}, refs[8];
    unsigned held=0;
    int screen=DefaultScreen(display);
    Window root=RootWindow(display,screen);
    Colormap cmap=DefaultColormap(display,screen);
    GC gc;
    if(DefaultDepth(display,screen)!=8 ||
       sscanf(xpm[0],"32 32 %u 1",&n)!=1 || n>8 || strcmp(xpm[1],"  c None")) return 0;
    /* Built-in, host-checked XPMs use one character per pixel, transparent
       space and flat Colibre RGB. Expand each byte across the XColor word. */
    for(i=2;i<=n;i++) {
        unsigned r,g,b;
        XColor screen_color;
        if(sscanf(xpm[i]+4,"#%2x%2x%2x",&r,&g,&b)!=3) goto fail;
        screen_color.red=r*257;
        screen_color.green=g*257;
        screen_color.blue=b*257;
        screen_color.flags=DoRed|DoGreen|DoBlue;
        if(!XAllocColor(display,cmap,&screen_color)) goto fail;
        refs[held++]=pixels[(unsigned char)xpm[i][0]]=screen_color.pixel;
    }
    icon->image=XCreatePixmap(display,root,32,32,8);
    if(!icon->image) goto fail;
    gc=XCreateGC(display,icon->image,0,NULL);
    if(!gc) goto fail;
    for(y=0;y<32;y++) {
        const char *row=xpm[1+n+y];
        for(x=0;x<32;) {
            unsigned first=x;
            unsigned char key=row[x];
            do {
                if(key!=' ') bits[4*y+x/8]|=1u<<(x%8);
                ++x;
            } while(x<32 && row[x]==key);
            XSetForeground(display,gc,key==' ' ? WhitePixel(display,screen) : pixels[key]);
            XFillRectangle(display,icon->image,gc,first,y,x-first,1);
        }
    }
    XFreeGC(display,gc);
    icon->mask=XCreateBitmapFromData(display,root,(const char*)bits,32,32);
    if(icon->mask) return 1;
fail:
    if(icon->image) XFreePixmap(display,icon->image);
    icon->image=None;
    if(held) XFreeColors(display,cmap,refs,held,0);
    return 0;
}

__attribute__((visibility("hidden")))
int native_cde_icon251(Window window,unsigned app) {
    static char **const artwork[]={LoWriter_m,LoCalc_m,LoDraw_m};
    struct cde_icon251 *icon;
    XWMHints *hints;
    int ok;
    if(app>=XtNumber(artwork) || !display || !window) return 0;
    icon=&cde_icons251[app];
    if(!icon->image && !make_cde_icon251(icon,artwork[app])) return 0;
    hints=XGetWMHints(display,window);
    if(!hints) return 0;
    hints->flags|=IconPixmapHint|IconMaskHint;
    hints->icon_pixmap=icon->image;
    hints->icon_mask=icon->mask;
    ok=XSetWMHints(display,window,hints);
    XFree(hints);
    XFlush(display);
    return ok;
}
