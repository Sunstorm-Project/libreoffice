#include <Xm/PushB.h>
typedef void (*strip_event251)(void*,int,int,int,int,int);
struct strip_key251 {
    Widget shell,button;
    void *peer;
    strip_event251 send;
    Pixmap icon;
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
    XtFree((char*)k);
}
/* Draw compact monochrome marks with the current desktop pixels. */
static Pixmap strip_icon251(Widget w,int shape) {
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
    XtVaGetValues(w,XmNforeground,&fg,XmNbackground,&bg,NULL);
    return XCreatePixmapFromBitmapData(display,RootWindowOfScreen(XtScreen(w)),
        (char*)marks[shape-1],8,9,fg,bg,DefaultDepthOfScreen(XtScreen(w)));
}
int sst251_strip_v1(void **handle,unsigned long parent,void *peer,strip_event251 send,
                    int icon,int x,int y,int width,int height,int enabled) {
    struct strip_key251 *k=*handle;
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
    if(icon<1 || icon>7 || width<1 || height<1 || !native_register() || !display) return 0;
    if(!k) {
        k=(struct strip_key251*)XtCalloc(1,sizeof(*k));
        k->peer=peer;k->send=send;
        k->shell=embedded_shell251("navigation",width,height,False);
        k->button=XtVaCreateManagedWidget("button",xmPushButtonWidgetClass,k->shell,
            XmNtraversalOn,False,XmNhighlightThickness,0,XmNshadowThickness,1,
            XmNmarginWidth,0,XmNmarginHeight,0,XmNrecomputeSize,False,
            XmNwidth,width,XmNheight,height,NULL);
        k->icon=strip_icon251(k->button,icon);
        XtVaSetValues(k->button,XmNlabelType,XmPIXMAP,XmNlabelPixmap,k->icon,NULL);
        XtAddCallback(k->button,XmNactivateCallback,strip_click251,(XtPointer)k);
        XtAddEventHandler(k->button,ButtonPressMask|ButtonReleaseMask,False,strip_mouse251,(XtPointer)k);
        XtAddCallback(k->shell,XmNdestroyCallback,strip_free251,(XtPointer)k);
        XtRealizeWidget(k->shell);
        if(!pass_editor_keys251(k->button) || !pass_editor_keys251(k->shell)) {
            fprintf(stderr,"Motif navigation keyboard routing failed\n");
            XtDestroyWidget(k->shell);
            return 0;
        }
        XReparentWindow(display,XtWindow(k->shell),parent,x,y);
        *handle=k;
    }
    XtSetSensitive(k->button,enabled);
    XtVaSetValues(k->shell,XtNwidth,width,XtNheight,height,NULL);
    XMoveResizeWindow(display,XtWindow(k->shell),x,y,width,height);
    XtMapWidget(k->shell);
    XFlush(display);
    return 1;
}
