/* SPDX-License-Identifier: MPL-2.0 */
#include <Xm/Label.h>
extern void native_help_wake251(unsigned);
/* Gadgets share their board's X window. A single dwell timer serves
   both strips and all open documents. Avoid scanning children in motion. */
static Widget helpBoard251,helpPopup251;
static XtIntervalId helpTimer251;
static Time helpStart251,helpLast251;
static void show_help251(XtPointer,XtIntervalId*);
static void arm_help251(unsigned delay) {
    helpTimer251=XtAppAddTimeOut(ctx,delay,show_help251,(XtPointer)helpBoard251);
    native_help_wake251(delay+1);
}
static void hide_help251(void) {
    if(helpTimer251) {XtRemoveTimeOut(helpTimer251);helpTimer251=0;}
    if(helpPopup251) {XtDestroyWidget(helpPopup251);helpPopup251=NULL;}
    helpBoard251=NULL;
}
static void show_help251(XtPointer ptr,XtIntervalId *id) {
    Widget board=(Widget)ptr;
    WidgetList children;
    Cardinal n,i;
    Window root,child;
    int x,y,rx,ry;
    unsigned int state;
    if(*id!=helpTimer251 || board!=helpBoard251) return;
    helpTimer251=0;
    if(helpLast251!=helpStart251) {
        /* Motion only updates a timestamp. Reschedule once at the old
           deadline, regardless of the number of intervening events. */
        Time delta=helpLast251-helpStart251;
        helpStart251=helpLast251;
        arm_help251(delta>600?600:(unsigned)delta);
        return;
    }
    if(!XtIsRealized(board) ||
       !XQueryPointer(display,XtWindow(board),&root,&child,&rx,&ry,&x,&y,&state) ||
       (state&(Button1Mask|Button2Mask|Button3Mask))) return;
    XtVaGetValues(board,XmNchildren,&children,XmNnumChildren,&n,NULL);
    for(i=0;i<n;++i) {
        Position left,top;
        Dimension width,height;
        XmString text=NULL;
        Widget label,w=children[i];
        int right,bottom;
        if(!XtIsManaged(w)) continue;
        XtVaGetValues(w,XmNx,&left,XmNy,&top,XmNwidth,&width,XmNheight,&height,NULL);
        if(x<left || x>=left+width || y<top || y>=top+height) continue;
        if(XmIsTextField(w)) return;
        XtVaGetValues(w,XmNlabelString,&text,NULL);
        if(!text) return;
        helpPopup251=XtVaCreatePopupShell("toolbarHelp",overrideShellWidgetClass,board,
            XtNallowShellResize,True,NULL);
        label=XtVaCreateManagedWidget("help",xmLabelWidgetClass,helpPopup251,
            XmNlabelString,text,XmNmarginWidth,4,XmNmarginHeight,2,NULL);
        XmStringFree(text);
        XtVaGetValues(label,XmNwidth,&width,XmNheight,&height,NULL);
        right=WidthOfScreen(XtScreen(board))-width-2;
        bottom=HeightOfScreen(XtScreen(board))-height-2;
        if(rx>right) rx=right;
        ry=ry+20>bottom?ry-height-6:ry+20;
        XtVaSetValues(helpPopup251,XtNx,rx<0?0:rx,XtNy,ry<0?0:ry,NULL);
        XtPopup(helpPopup251,XtGrabNone);
        return;
    }
}
static void input_help251(Widget board,XtPointer data,XEvent* event,Boolean* dispatch) {
    int hover=event->type==EnterNotify || event->type==MotionNotify;
    Time when=0;
    if(hover) {
        unsigned state=event->type==MotionNotify?event->xmotion.state:event->xcrossing.state;
        when=event->type==MotionNotify?event->xmotion.time:event->xcrossing.time;
        if(state&(Button1Mask|Button2Mask|Button3Mask)) hover=0;
    }
    if(hover && board==helpBoard251 && helpTimer251) {
        helpLast251=when;
        return;
    }
    if(board==helpBoard251 || hover) hide_help251();
    if(!hover) return;
    helpBoard251=board;
    helpLast251=helpStart251=when;
    arm_help251(600);
}
static void drop_help251(Widget board,XtPointer data,XtPointer call) {
    if(board!=helpBoard251) return;
    /* The parent is already destroying its popup children. */
    helpPopup251=NULL;
    hide_help251();
}
static void watch_help251(Widget board) {
    XtAddCallback(board,XmNdestroyCallback,drop_help251,NULL);
    XtAddEventHandler(board,PointerMotionMask|EnterWindowMask|LeaveWindowMask|
        ButtonPressMask|KeyPressMask|StructureNotifyMask,False,input_help251,NULL);
}
