/* SPDX-License-Identifier: MPL-2.0 */
#include <Xm/DrawingA.h>

/* The spinner has no document pixels. Use one short X arc, the widget's
   existing CDE foreground and no offscreen image or font lookup. */
struct busy251 {
    Widget w;
    XtIntervalId timer;
    unsigned frame;
    GC gc;
    Pixel foreground;
    int active,mapped,covered;
};
static void paint_busy251(struct busy251 *b) {
    Dimension width,height;
    int size,x,y;
    XGCValues values;
    Widget w=b->w;
    if(!b->mapped || b->covered || !XtIsRealized(w)) return;
    XtVaGetValues(w,XmNwidth,&width,XmNheight,&height,XmNforeground,&values.foreground,NULL);
    size=width<height?width:height;
    if(size<6) return;
    if(size>20) size=20;
    x=(width-size)/2;y=(height-size)/2;
    XClearArea(XtDisplay(w),XtWindow(w),x,y,size,size,False);
    if(!b->active) return;
    if(!b->gc || values.foreground!=b->foreground) {
        if(b->gc) XtReleaseGC(w,b->gc);
        values.line_width=2;
        b->foreground=values.foreground;
        b->gc=XtGetGC(w,GCForeground|GCLineWidth,&values);
    }
    XDrawArc(XtDisplay(w),XtWindow(w),b->gc,x+2,y+2,size-4,size-4,
             (int)b->frame*(-45*64),240*64);
}
static void tick_busy251(XtPointer data,XtIntervalId *id);
static void schedule_busy251(struct busy251 *b) {
    if(b->active && b->mapped && !b->covered) {
        if(!b->timer)
            b->timer=XtAppAddTimeOut(XtWidgetToApplicationContext(b->w),200,tick_busy251,b);
    } else {
        if(b->timer) {XtRemoveTimeOut(b->timer);b->timer=0;}
        if(b->gc) {XtReleaseGC(b->w,b->gc);b->gc=NULL;}
    }
}
static void tick_busy251(XtPointer data,XtIntervalId *id) {
    struct busy251 *b=(struct busy251*)data;
    (void)id;
    b->timer=0;
    b->frame=(b->frame+1)%8;
    paint_busy251(b);
    schedule_busy251(b);
}
static void event_busy251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    struct busy251 *b=(struct busy251*)data;
    (void)w;(void)dispatch;
    switch(event->type) {
        case MapNotify:b->mapped=1;b->covered=0;break;
        case UnmapNotify:b->mapped=0;break;
        case VisibilityNotify:b->covered=event->xvisibility.state==VisibilityFullyObscured;break;
        case Expose:if(event->xexpose.count) return;break;
        default:return;
    }
    paint_busy251(b);
    schedule_busy251(b);
}
static void destroy_busy251(Widget w,XtPointer data,XtPointer unused) {
    struct busy251 *b=(struct busy251*)data;
    (void)unused;
    if(b->timer) XtRemoveTimeOut(b->timer);
    if(b->gc) XtReleaseGC(w,b->gc);
    XtFree((char*)b);
}
static void busy_state251(Widget w,int active) {
    struct busy251 *b=NULL;
    XtVaGetValues(w,XmNuserData,&b,NULL);
    if(!b) {
        b=(struct busy251*)XtCalloc(1,sizeof(*b));
        b->w=w;
        XtVaSetValues(w,XmNuserData,b,NULL);
        XtAddEventHandler(w,StructureNotifyMask|ExposureMask|VisibilityChangeMask,False,event_busy251,b);
        XtAddCallback(w,XmNdestroyCallback,destroy_busy251,b);
    }
    if(b->active==!!active) return;
    b->active=!!active;
    b->frame=0;
    paint_busy251(b);
    schedule_busy251(b);
}
