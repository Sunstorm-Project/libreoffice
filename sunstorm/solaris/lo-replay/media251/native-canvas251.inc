#include <Xm/DrawingA.h>
#include <X11/Xutil.h>
/* One Xt pointer grab per display, shared by dialogs and embedded editors.
   Keep no owner after rejection, unmap or a deferred Xt destruction. */
static Widget pointer_owner251;
static int capture_pointer251(Widget w,int popup,int operation) {
    if(!w) return 0;
    switch(operation) {
    case GRAB251:
        if(pointer_owner251==w) return 1;
        if(pointer_owner251 || popup || !XtIsRealized(w)) return 0;
        if(XtGrabPointer(w,False,ButtonPressMask|ButtonReleaseMask|PointerMotionMask,
                         GrabModeAsync,GrabModeAsync,None,None,CurrentTime)!=GrabSuccess) return 0;
        pointer_owner251=w;
        return 1;
    case HASGRAB251:
        return pointer_owner251==w;
    case UNGRAB251:
        if(pointer_owner251!=w) return 0;
        pointer_owner251=NULL;
        XtUngrabPointer(w,CurrentTime);
        return 1;
    default: return 0;
    }
}
int sst251_canvas_capture_v1(struct canvas251 *surface,int operation) {
    return capture_pointer251((Widget)surface->widget,0,operation);
}
/* Widget-owned binding. The form detaches the borrowed Weld surface
   before requesting widget destruction, including on partial builds. */
struct canvas_binding251 { struct canvas251 *surface; unsigned refs; int im,focused,cursorShape;
    XtIntervalId timer;
    int pending,left,top,right,bottom;
};
#include "native-canvas-input251.inc"
static void release_canvas251(struct canvas_binding251 *b) {
    if(--b->refs==0) XtFree((char *)b);
}
static void detach_canvas251(Widget w) {
    struct canvas_binding251 *b=NULL;
    XtVaGetValues(w,XmNuserData,&b,NULL);
    if(pointer_owner251==w) capture_pointer251(w,0,UNGRAB251);
    if(b && b->surface) {
        if(b->pending) {
            XtRemoveTimeOut(b->timer);
            b->pending=0;
        }
        if(b->im) {XmImUnregister(w);b->im=0;}
        if(b->surface->widget==w) {
            b->surface->widget=NULL;
            b->surface->refresh=NULL;
            b->surface->configure=NULL;
        }
        b->surface=NULL;
    }
}
/* Per-expose scratch space, independent of the document size. Read the
   installed colormap without allocating cells or dithering UI colors. */
/* These are our own XmDrawingArea and XmList children, created with
   the shell's default visual. Xt already knows their geometry and map. */
struct paint_target251 {
    Visual *visual;
    Colormap colormap;
};
struct paint_cache251 {
    XColor colors[256];
    unsigned long keys[256];
    unsigned char pixels[256];
    int ready,blendedOn;
    Pixel background,foreground;
    GC gc;
    XImage *image;
};
static void begin_paint251(struct paint_cache251 *cache) {
    cache->ready=0;
    cache->gc=NULL;
    cache->image=NULL;
}
static void end_paint251(struct paint_cache251 *cache) {
    if(cache->image) XDestroyImage(cache->image);
    if(cache->gc) XFreeGC(display,cache->gc);
}
/* 12x12 symbolic masks. Use existing CDE foreground and background
   pixels directly, including on a full 8-bit colormap. */
static int paint_symbol251(struct paint_cache251 *cache,Drawable dest,struct canvas251 *c,
                            int x,int y,int width,int height,int dx,int dy) {
#include "symbol-masks251.inc"
    XPoint points[192];
    int count=0;
    Pixel fg=cache->foreground,bg=cache->background;
    int i,j,side,left,top;
    GC gc=cache->gc;
    if(c->symbol<1 || c->symbol>(int)XtNumber(marks)) return 0;
    side=c->width<c->height?c->width:c->height;
    if(side>24) side=24;
    if(side<1) return 0;
    left=(c->width-side)/2;top=(c->height-side)/2;
    XSetForeground(display,gc,bg);
    XFillRectangle(display,dest,gc,dx,dy,width,height);
    XSetForeground(display,gc,fg);
    for(j=y>top?0:top-y;j<height && y+j<top+side;j++) {
        const unsigned mask=marks[c->symbol-1][(y+j-top)*12/side];
        if(!mask) continue;
        for(i=x>left?0:left-x;i<width && x+i<left+side;i++) {
            if(mask & (1U<<((x+i-left)*12/side))) {
                points[count++]=(XPoint){dx+i,dy+j};
                if(count==(int)XtNumber(points)) {
                    XDrawPoints(display,dest,gc,points,count,CoordModeOrigin);
                    count=0;
                }
            }
        }
    }
    if(count) XDrawPoints(display,dest,gc,points,count,CoordModeOrigin);
    return 1;
}
static int paint_at251(Drawable dest,struct canvas251 *c,const struct paint_target251 *attr,
                           int x,int y,int width,int height,int dx,int dy,struct paint_cache251 *cache) {
    XColor *colors=cache->colors;
    unsigned long *keys=cache->keys;
    unsigned char *pixels=cache->pixels;
    XImage *image;
    int i,j,n,bg;
    Pixel background=cache->background;
    if(width<1 || height<1) return 0;
    if(!cache->gc) cache->gc=XCreateGC(display,dest,0,NULL);
    if(!cache->gc) return 0;
    if(c->symbol) return paint_symbol251(cache,dest,c,x,y,width,height,dx,dy);
    n=attr->visual->map_entries;
    if(n<1 || n>256 || background>=(Pixel)n) return 0;
    bg=(int)background;
    if(!cache->ready) {
        for(i=0;i<n;i++) colors[i].pixel=i;
        if(!XQueryColors(display,attr->colormap,colors,n)) return 0;
        cache->blendedOn=-1;
        memset(keys,0,sizeof(cache->keys));
        cache->ready=1;
    } else if(cache->blendedOn>=0 && cache->blendedOn!=bg) {
        /* Selected cells can invert the CDE colors within one expose.
           Invalidate only if an entry depended on the previous paper.
           Keep the X palette, strip and drawing context for this batch. */
        cache->blendedOn=-1;
        memset(keys,0,sizeof(cache->keys));
    }
    /* Reuse one eight-line strip across all cells of this expose.
       Validate the packed 8-bit format before writing individual bytes. */
    image=cache->image;
    if(!image || image->width<width) {
        if(image) XDestroyImage(image);
        cache->image=NULL;
        image=XCreateImage(display,attr->visual,8,ZPixmap,0,NULL,width,8,8,0);
        if(!image) return 0;
        if(image->bits_per_pixel!=8 || image->bytes_per_line<width) {
            XDestroyImage(image);return 0;
        }
        image->data=calloc(8,image->bytes_per_line);
        if(!image->data) {XDestroyImage(image);return 0;}
        cache->image=image;
    }
    for(j=0;j<height;j++) {
        int row=j%8;
        unsigned char *out=(unsigned char *)image->data+row*image->bytes_per_line;
        int base=0;
        while(base<width) {
            unsigned long span[64];
            int count=width-base>64?64:width-base;
            c->span(c->data,x+base,y+j,count,span);
            for(i=0;i<count;i++) {
                unsigned long pixel=span[i];
                int a,r,g,b,slot;
                if(i && pixel==span[i-1]) {
                    out[base+i]=out[base+i-1];
                    continue;
                }
                a=(pixel>>24)&255;
                if(!a) {out[base+i]=(unsigned char)background;continue;}
                r=(pixel>>16)&255;g=(pixel>>8)&255;b=pixel&255;
                slot=(r*17+g*7+b*3+a)&255;
                if(keys[slot]!=pixel) {
                    if(a!=255) {
                        cache->blendedOn=bg;
                        r=(r*a+(colors[bg].red>>8)*(255-a))/255;
                        g=(g*a+(colors[bg].green>>8)*(255-a))/255;
                        b=(b*a+(colors[bg].blue>>8)*(255-a))/255;
                    }
                    pixels[slot]=nearest_color251(colors,n,r,g,b);
                    keys[slot]=pixel;
                }
                out[base+i]=(unsigned char)pixels[slot];
            }
            base+=count;
        }
        if(row==7 || j==height-1)
            XPutImage(display,dest,cache->gc,image,0,0,dx,dy+j-row,width,row+1);
    }
    return 1;
}
static void expose_canvas251(Widget w,XtPointer data,XtPointer event) {
    struct canvas_binding251 *binding=(struct canvas_binding251 *)data;
    struct canvas251 *c=binding->surface;
    XmDrawingAreaCallbackStruct *cb=(XmDrawingAreaCallbackStruct *)event;
    struct paint_target251 attr;
    struct paint_cache251 cache;
    Dimension fullWidth=0,fullHeight=0;
    int depth=0,x=0,y=0,width,height;
    int pending=binding->pending;
    if(pending) {
        if(cb) XtRemoveTimeOut(binding->timer);
        binding->pending=0;
    }
    if(!c || c->widget!=w || !XtIsRealized(w)) return;
    XtVaGetValues(w,XmNwidth,&fullWidth,XmNheight,&fullHeight,
                  XmNbackground,&cache.background,XmNforeground,&cache.foreground,
                  XmNdepth,&depth,XmNcolormap,&attr.colormap,NULL);
    if(depth!=8 || DefaultDepthOfScreen(XtScreen(w))!=8) return;
    attr.visual=DefaultVisualOfScreen(XtScreen(w));
    width=fullWidth;height=fullHeight;
    if(cb && cb->event && cb->event->type==Expose) {
        XExposeEvent *e=&cb->event->xexpose;
        x=e->x;y=e->y;width=e->width;height=e->height;
    }
    /* A real expose may arrive before our timeout. Consume both in
       one paint, clearing pending before begin can request more work. */
    if(pending) {
        int right=x+width,bottom=y+height;
        if(!cb || binding->left<x) x=binding->left;
        if(!cb || binding->top<y) y=binding->top;
        if(!cb || binding->right>right) right=binding->right;
        if(!cb || binding->bottom>bottom) bottom=binding->bottom;
        width=right-x;height=bottom-y;
    }
    if(x<0 || y<0 || x>=fullWidth || y>=fullHeight) return;
    if(width>fullWidth-x) width=fullWidth-x;
    if(height>fullHeight-y) height=fullHeight-y;
    if(width<=0 || height<=0) return;
    ++binding->refs;
    if(!c->begin(c->data,fullWidth,fullHeight,x,y,width,height) || binding->surface!=c) {
        if(binding->surface==c) fprintf(stderr,"Motif canvas begin failed\n");
        release_canvas251(binding);
        return;
    }
    begin_paint251(&cache);
    if(!paint_at251(XtWindow(w),c,&attr,x,y,width,height,x,y,&cache))
        fprintf(stderr,"Motif canvas upload failed\n");
    end_paint251(&cache);
    c->end(c->data);
    release_canvas251(binding);
}
static void canvas_input251(Widget w,XtPointer data,XEvent *e,Boolean *dispatch) {
    struct canvas_binding251 *binding=(struct canvas_binding251 *)data;
    struct canvas251 *c=binding->surface;
    if(!c || !c->input) return;
    if(e->type!=ButtonPress && e->type!=ButtonRelease && e->type!=MotionNotify) {
        if(e->type==UnmapNotify && pointer_owner251==w)
            capture_pointer251(w,0,UNGRAB251);
        canvas_key251(w,binding,e,dispatch);
        return;
    }
    if(e->type==ButtonPress || e->type==ButtonRelease || e->type==MotionNotify) {
        int kind=e->type==ButtonPress?1:e->type==ButtonRelease?2:3;
        int button=kind==3?0:e->xbutton.button;
        if(c->input(c->data,kind,e->xbutton.x,e->xbutton.y,button,e->xbutton.state)) *dispatch=False;
    }
}
/* Keep the old pixels until their replacement is ready. A zero extent
   means through the edge, resolved against the geometry at paint time. */
static void flush_canvas251(XtPointer data,XtIntervalId *id) {
    struct canvas_binding251 *b=(struct canvas_binding251 *)data;
    Widget w;
    if(!b->pending || b->timer!=*id) return;
    w=b->surface?(Widget)b->surface->widget:NULL;
    if(!w || !XtIsRealized(w)) { b->pending=0;return; }
    expose_canvas251(w,data,NULL);
}
static void canvas_refresh251(void *widget,int x,int y,int w,int h) {
    Widget canvas=(Widget)widget;
    struct canvas_binding251 *b=NULL;
    int right,bottom;
    if(!XtIsRealized(canvas) || w<0 || h<0 || x>=65535 || y>=65535) return;
    right=(!w || x>65535-w)?65535:x+w;
    bottom=(!h || y>65535-h)?65535:y+h;
    if(right<=0 || bottom<=0) return;
    if(x<0) x=0;
    if(y<0) y=0;
    XtVaGetValues(canvas,XmNuserData,&b,NULL);
    if(!b || !b->surface || b->surface->widget!=canvas) return;
    if(!b->pending || x<b->left) b->left=x;
    if(!b->pending || y<b->top) b->top=y;
    if(!b->pending || right>b->right) b->right=right;
    if(!b->pending || bottom>b->bottom) b->bottom=bottom;
    if(b->pending) return;
    b->pending=1;
    b->timer=XtAppAddTimeOut(XtWidgetToApplicationContext(canvas),0,flush_canvas251,b);
}
static void forget_canvas251(Widget w,XtPointer data,XtPointer unused) {
    detach_canvas251(w);
    release_canvas251((struct canvas_binding251 *)data);
}
static Widget make_canvas251(Widget parent,struct canvas251 *c) {
    struct canvas_binding251 *binding=(struct canvas_binding251 *)XtCalloc(1,sizeof(*binding));
    Widget w=XtVaCreateManagedWidget("canvas",xmDrawingAreaWidgetClass,parent,
        XmNunitType,XmPIXELS,XmNwidth,c->width,XmNheight,c->height,XmNresizePolicy,XmRESIZE_NONE,XmNuserData,binding,NULL);
    binding->surface=c;binding->refs=1;
    c->widget=w;c->refresh=canvas_refresh251;c->configure=configure_canvas251;
    XtAddCallback(w,XmNexposeCallback,expose_canvas251,(XtPointer)binding);
    XtAddCallback(w,XmNdestroyCallback,forget_canvas251,(XtPointer)binding);
    if(c->input) XtAddEventHandler(w,ButtonPressMask|ButtonReleaseMask|ButtonMotionMask|KeyPressMask|KeyReleaseMask|FocusChangeMask|StructureNotifyMask,
        False,canvas_input251,(XtPointer)binding);
    return w;
}

/* Embedded custom widgets share the same paint and input paths as dialogs.
   Pointer capture belongs to the child rather than the shell. */
int sst251_embedded_canvas_v3(void **slot,unsigned long parent,struct canvas251 *c,
                              int width,int height,int enabled) {
    Widget shell=(Widget)*slot;
    if(!parent) {
        if(shell) {
            if(c && c->widget) detach_canvas251((Widget)c->widget);
            XUnmapWindow(display,XtWindow(shell));
            XReparentWindow(display,XtWindow(shell),DefaultRootWindow(display),0,0);
            XSync(display,False);
            *slot=NULL;
            XtDestroyWidget(shell);
        }
        return 1;
    }
    if(!native_register() || !display || !c || width<=0 || height<=0) return 0;
    if(!shell) {
        Widget child;
        /* XmImMbLookupString needs Motif's VendorShell extension even
           when the canvas is reparented into an existing X window. */
        shell=embedded_shell251("embedded",width,height,False);
        c->width=width;c->height=height;
        child=make_canvas251(shell,c);
        XtRealizeWidget(shell);
        XReparentWindow(display,XtWindow(shell),parent,0,0);
        *slot=shell;
        configure_canvas251(child);
        XtMapWidget(shell);
    }
    if(!enabled && pointer_owner251==c->widget)
        capture_pointer251((Widget)c->widget,0,UNGRAB251);
    XtSetSensitive(shell,enabled);
    XtVaSetValues(shell,XtNwidth,width,XtNheight,height,NULL);
    XFlush(display);
    return 1;
}
