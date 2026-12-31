/* SPDX-License-Identifier: MPL-2.0 */
/* XmToggleButton on Solaris 2.5.1 is binary. Retain its real indicator,
   focus, label and activation. Superimpose the mixed dash after Xt draws.
   Check buttons never own a list, so they can share the paint timer slot. */
static void paint_mixed251(XtPointer data,XtIntervalId *unused) {
    struct widget_binding251 *b=(struct widget_binding251*)data;
    Widget w=b->w;
    Dimension edge,margin,shadow,highlight,height;
    XGCValues ink;
    GC gc;
    int x,size;
    (void)unused;
    b->artTimer=0;
    if(!b->state || !b->mixed || !XtIsRealized(w) || !XtIsManaged(w)) return;
    XtVaGetValues(w,XmNindicatorSize,&edge,XmNmarginWidth,&margin,
                  XmNshadowThickness,&shadow,XmNhighlightThickness,&highlight,
                  XmNheight,&height,XmNforeground,&ink.foreground,NULL);
    if(!height || edge<3 || edge>height) return;
    size=edge>8?edge-6:edge-2;
    x=margin+shadow+highlight+(edge-size)/2;
    gc=XtGetGC(w,GCForeground,&ink);
    XFillRectangle(display,XtWindow(w),gc,x,(height-2)/2,size,2);
    XtReleaseGC(w,gc);
}
static void queue_mixed251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    struct widget_binding251 *b=(struct widget_binding251*)data;
    (void)w;(void)event;(void)dispatch;
    if(b->mixed && !b->artTimer)
        b->artTimer=XtAppAddTimeOut(ctx,0,paint_mixed251,(XtPointer)b);
}
static void mixed_state251(struct widget_binding251 *b,int mixed) {
    EventMask mask=ExposureMask|StructureNotifyMask|ButtonReleaseMask|FocusChangeMask;
    if(!b || b->mixed==mixed) return;
    b->mixed=mixed;
    if(mixed) {
        XtAddEventHandler(b->w,mask,False,queue_mixed251,(XtPointer)b);
        if(XtIsRealized(b->w)) queue_mixed251(b->w,(XtPointer)b,NULL,NULL);
    } else {
        XtRemoveEventHandler(b->w,mask,False,queue_mixed251,(XtPointer)b);
        if(b->artTimer) {XtRemoveTimeOut(b->artTimer);b->artTimer=0;}
        if(XtIsRealized(b->w)) XClearArea(display,XtWindow(b->w),0,0,0,0,True);
    }
}
