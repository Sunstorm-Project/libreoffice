extern int bind_drop251(void *,unsigned long);
extern int dispatch_drop251(void *,XEvent *);
static void drop_event251(Widget w,XtPointer arg,XEvent *event,Boolean *dispatch) {
    struct widget_binding251 *b=(struct widget_binding251 *)arg;
    if(b->state && b->state->target && event->type==ClientMessage &&
       dispatch_drop251(b->state->target,event)) *dispatch=False;
}
static int attach_drop251(struct widget_binding251 *b) {
    if(!b->state->target || !XtIsRealized(b->w)) return 0;
    if(b->dropBound) return 1;
    /* The selection manager uses a separate X connection. */
    XSync(XtDisplay(b->w),False);
    if(!bind_drop251(b->state->target,XtWindow(b->w))) return 0;
    XtAddEventHandler(b->w,NoEventMask,True,drop_event251,(XtPointer)b);
    b->dropBound=1;
    return 1;
}
static void drag_event251(Widget w,XtPointer data,XEvent *ev,Boolean *dispatch) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    struct widgetops251 *p=b->state;
    if(!p || !p->dragOwner || !p->drag) return;
    if(ev->type==ButtonPress) {
        b->dragButton=ev->xbutton.button<=2?ev->xbutton.button:0;
        b->dragX=ev->xbutton.x;b->dragY=ev->xbutton.y;
    } else if(ev->type==ButtonRelease) b->dragButton=0;
    else if(ev->type==MotionNotify && b->dragButton) {
        int button=b->dragButton;
        if(!(ev->xmotion.state&(button==1?Button1Mask:Button2Mask))) {b->dragButton=0;return;}
        if(abs(ev->xmotion.x-b->dragX)<5 && abs(ev->xmotion.y-b->dragY)<5) return;
        b->dragButton=0;
        if(p->drag(p->dragOwner,b->dragX,b->dragY,button)) *dispatch=False;
    }
}
static void watch_drag251(struct widget_binding251 *b,int enabled) {
    EventMask mask=ButtonPressMask|ButtonReleaseMask|ButtonMotionMask;
    if(enabled==b->dragBound) return;
    if(enabled) XtInsertEventHandler(b->w,mask,False,drag_event251,(XtPointer)b,XtListHead);
    else XtRemoveEventHandler(b->w,mask,False,drag_event251,(XtPointer)b);
    b->dragButton=0;b->dragBound=enabled;
}
