#include <Xm/PushB.h>
typedef void (*strip_event251)(void*,int,int,int,int,int);
struct strip_key251 {
    Widget shell,button;
    void *peer;
    strip_event251 send;
    Pixmap icon,dim;
    Window parent;
    int shape,x,y,width,height,enabled;
};
static void strip_mouse251(Widget w,XtPointer data,XEvent *e,Boolean *dispatch) {
    struct strip_key251 *k=(struct strip_key251*)data;
    if(!k->peer || (e->type!=ButtonPress && e->type!=ButtonRelease)) return;
    if(e->xbutton.button!=Button1 && e->xbutton.button!=Button3) return;
    k->send(k->peer,e->type==ButtonPress?1:2,e->xbutton.x,e->xbutton.y,e->xbutton.button,e->xbutton.state);
}
static void strip_click251(Widget w,XtPointer data,XtPointer call) {
    struct strip_key251 *k=(struct strip_key251*)data;
    if(k->peer) k->send(k->peer,3,0,0,0,0);
}
static void strip_free251(Widget w,XtPointer data,XtPointer call) {
    struct strip_key251 *k=(struct strip_key251*)data;
    if(k->icon) XFreePixmap(display,k->icon);
    if(k->dim) XFreePixmap(display,k->dim);
    XtFree((char*)k);
}
/* Draw compact monochrome marks with the current desktop pixels. */
static Pixmap strip_icon251(Widget w,int shape,int inactive) {
    Pixel fg,bg;
    static const unsigned char marks[][9]={
        {0x42,0x62,0x72,0x7a,0x7e,0x7a,0x72,0x62,0x42},
        {0x40,0x60,0x70,0x78,0x7c,0x78,0x70,0x60,0x40},
        {2,6,14,30,62,30,14,6,2},
        {0x42,0x46,0x4e,0x5e,0x7e,0x5e,0x4e,0x46,0x42},
        {0,8,8,8,127,8,8,8,0},
        {0,0,127,62,28,8,0,0,0},
        {0,0,8,28,62,127,0,0,0}
    };
    XtVaGetValues(w,inactive?XmNbottomShadowColor:XmNforeground,&fg,XmNbackground,&bg,NULL);
    if(fg==bg) return None;
    return XCreatePixmapFromBitmapData(display,RootWindowOfScreen(XtScreen(w)),
        (char*)marks[shape-1],8,9,fg,bg,DefaultDepthOfScreen(XtScreen(w)));
}
int sst251_strip_v1(void **handle,unsigned long parent,void *peer,strip_event251 send,
                    int icon,int x,int y,int width,int height,int enabled) {
    struct strip_key251 *k;
    int created,reparent,moved,resized,changed;
    if(!handle) return 0;
    k=*handle;
    if(!parent) {
        if(k) {
            k->peer=NULL;*handle=NULL;
            XUnmapWindow(display,XtWindow(k->shell));
            XReparentWindow(display,XtWindow(k->shell),DefaultRootWindow(display),0,0);
            XSync(display,False);
            XtDestroyWidget(k->shell);
        }
        return 1;
    }
    if(!peer || !send || icon<1 || icon>7 || width<1 || width>65535 ||
       height<1 || height>65535 || (!k && !native_register()) || !display) return 0;
    /* Each refresh visits all buttons. Only the changed ones need
       Xt resources or X requests. Hidden buttons release their handles. */
    created=k==NULL;
    if(!created && (k->peer!=peer || k->send!=send || k->shape!=icon))
        return 0;
    enabled=!!enabled;
    reparent=created || k->parent!=parent;
    moved=reparent || k->x!=x || k->y!=y;
    resized=created || k->width!=width || k->height!=height;
    changed=created || k->enabled!=enabled;
    if(!moved && !resized && !changed) return 1;
    if(created) {
        k=(struct strip_key251*)XtCalloc(1,sizeof(*k));
        k->peer=peer;k->send=send;k->shape=icon;
        k->shell=embedded_shell251("navigation",width,height,False);
        k->button=XtVaCreateManagedWidget("button",xmPushButtonWidgetClass,k->shell,
            XmNtraversalOn,False,XmNhighlightThickness,0,XmNshadowThickness,1,
            XmNmarginWidth,0,XmNmarginHeight,0,XmNrecomputeSize,False,
            XmNwidth,width,XmNheight,height,NULL);
        XtAddCallback(k->shell,XmNdestroyCallback,strip_free251,(XtPointer)k);
        k->icon=strip_icon251(k->button,icon,0);
        if(!k->icon) {XtDestroyWidget(k->shell);return 0;}
        XtVaSetValues(k->button,XmNlabelType,XmPIXMAP,XmNlabelPixmap,k->icon,NULL);
        XtAddCallback(k->button,XmNactivateCallback,strip_click251,(XtPointer)k);
        XtAddEventHandler(k->button,ButtonPressMask|ButtonReleaseMask,False,strip_mouse251,(XtPointer)k);
    }
    /* Motif 1.2 leaves an insensitive pixmap button blank without an
       explicit image. Borrow the button's shadow color on first use. */
    if(!enabled && !k->dim) {
        k->dim=strip_icon251(k->button,icon,1);
        if(!k->dim) {
            if(created) XtDestroyWidget(k->shell);
            return 0;
        }
        XtVaSetValues(k->button,XmNlabelInsensitivePixmap,k->dim,NULL);
    }
    if(changed) XtSetSensitive(k->button,enabled);
    if(created) {
        XtRealizeWidget(k->shell);
        if(!pass_editor_keys251(k->button) || !pass_editor_keys251(k->shell)) {
            fprintf(stderr,"Motif navigation keyboard routing failed\n");
            XtDestroyWidget(k->shell);
            return 0;
        }
        *handle=k;
    }
    if(reparent) {
        XReparentWindow(display,XtWindow(k->shell),parent,x,y);
        k->parent=parent;
    }
    if(resized) XtVaSetValues(k->shell,XtNwidth,width,XtNheight,height,NULL);
    if(moved || resized) XMoveResizeWindow(display,XtWindow(k->shell),x,y,width,height);
    if(created) XtMapWidget(k->shell);
    k->enabled=enabled;k->x=x;k->y=y;k->width=width;k->height=height;
    XFlush(display);
    return 1;
}
