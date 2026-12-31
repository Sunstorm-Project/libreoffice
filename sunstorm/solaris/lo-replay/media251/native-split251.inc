/* SPDX-License-Identifier: MPL-2.0 */
#include <X11/cursorfont.h>

/* The native shell owns the sash. No pointer to the document model is
   captured by an event handler, including while a dialog is retiring. */
struct split251 {
    Widget box,pane[2],sash;
    Cursor cursor;
    int dragging,offset;
};
static void release_split251(Widget w,XtPointer data,XtPointer call) {
    struct split251 *pair=(struct split251*)data;
    if(pair->cursor) XFreeCursor(XtDisplay(w),pair->cursor);
    XtFree((char*)pair);
}
static int place_sash251(struct split251 *pair,int pixel) {
    Dimension width;
    int position;
    XtVaGetValues(pair->box,XmNwidth,&width,NULL);
    if(width<32) return 0;
    if(pixel<12) pixel=12;
    if(pixel>width-20) pixel=width-20;
    position=(pixel*1000+width/2)/width;
    /* Both panes depend on this one attachment. Motif moves their
       edges together and maintains the fraction as the form resizes. */
    XtVaSetValues(pair->sash,XmNleftPosition,position,NULL);
    return 1;
}
static int split_op251(Widget w,int operation,int *value) {
    struct split251 *pair=NULL;
    Dimension size;
    if(!w || !value) return 0;
    XtVaGetValues(w,XmNuserData,&pair,NULL);
    if(!pair || pair->box!=w) return 0;
    if(operation==READSPLIT251) {
        XtVaGetValues(pair->pane[0],pair->sash?XmNwidth:XmNheight,&size,NULL);
        *value=size;
    } else if(operation==WRITESPLIT251) {
        if(pair->sash) {
            if(!place_sash251(pair,*value)) return 0;
        } else {
            Dimension total;
            XtVaGetValues(w,XmNheight,&total,NULL);
            if(total<2) return 0;
            if(*value<1) *value=1;
            if(*value>=total) *value=total-1;
            XtVaSetValues(pair->pane[0],XmNheight,*value,NULL);
        }
        return split_op251(w,READSPLIT251,value);
    } else return 0;
    return 1;
}
static void input_sash251(Widget w,XtPointer data,XEvent *e,Boolean *dispatch) {
    struct split251 *pair=(struct split251*)data;
    Position x;
    int next;
    if(e->type==EnterNotify) {
        if(!pair->cursor) pair->cursor=XCreateFontCursor(XtDisplay(w),XC_sb_h_double_arrow);
        if(pair->cursor) XDefineCursor(XtDisplay(w),XtWindow(w),pair->cursor);
        return;
    }
    if(e->type==ButtonPress && e->xbutton.button==Button1) {
        pair->dragging=1;
        pair->offset=e->xbutton.x;
        *dispatch=False;
        XmProcessTraversal(w,XmTRAVERSE_CURRENT);
        return;
    }
    XtVaGetValues(w,XmNx,&x,NULL);
    if(e->type==KeyPress) {
        int step=(e->xkey.state&ControlMask)?1:8;
        switch(XLookupKeysym(&e->xkey,0)) {
        case XK_Left: next=x-step;break;
        case XK_Right: next=x+step;break;
        case XK_Home: next=0;break;
        case XK_End: next=65535;break;
        default:return;
        }
    } else if(pair->dragging && e->type==MotionNotify && (e->xmotion.state&Button1Mask))
        next=x+e->xmotion.x-pair->offset;
    else if(pair->dragging && e->type==ButtonRelease && e->xbutton.button==Button1) {
        pair->dragging=0;
        next=x+e->xbutton.x-pair->offset;
    } else return;
    *dispatch=False;
    if(next!=x) place_sash251(pair,next);
}
static int arrange_split251(struct form251 *f,int index) {
    struct layout251 *l=f->layout+index;
    Widget box=f->widgets[index],panes[2];
    struct split251 *pair;
    int i,n=0,width=8,height=1,first=0;
    for(i=index+1;i<f->count;++i) if(f->layout[i].parent==index) {
        if(n==2 || f->items[i].kind!=PANE251 || !f->widgets[i]) return 0;
        panes[n++]=f->widgets[i];
    }
    if(n!=2) return 0;
    pair=(struct split251*)XtCalloc(1,sizeof(*pair));
    pair->box=box;pair->pane[0]=panes[0];pair->pane[1]=panes[1];
    XtVaSetValues(box,XmNuserData,pair,NULL);
    XtAddCallback(box,XmNdestroyCallback,release_split251,(XtPointer)pair);
    if(l->vertical) return 1;
    for(i=0;i<2;++i) {
        Dimension pw,ph;
        XtWidgetGeometry wanted;
        XtVaGetValues(panes[i],XmNwidth,&pw,XmNheight,&ph,NULL);
        memset(&wanted,0,sizeof(wanted));
        XtQueryGeometry(panes[i],NULL,&wanted);
        if((wanted.request_mode&CWWidth) && wanted.width>pw) pw=wanted.width;
        if((wanted.request_mode&CWHeight) && wanted.height>ph) ph=wanted.height;
        if(i==0) first=pw;
        width+=pw;
        if(ph>height) height=ph;
    }
    if(l->width>width) width=l->width;
    if(l->height>height) height=l->height;
    if(width<32) width=32;
    if(width>32767 || height>32767) return 0;
    XtVaSetValues(box,XmNwidth,width,XmNheight,height,NULL);
    pair->sash=XtVaCreateWidget("sash",xmSeparatorWidgetClass,box,
        XmNorientation,XmVERTICAL,XmNseparatorType,XmSHADOW_ETCHED_IN,
        XmNtraversalOn,True,XmNwidth,8,XmNleftAttachment,XmATTACH_POSITION,
        XmNtopAttachment,XmATTACH_FORM,XmNbottomAttachment,XmATTACH_FORM,NULL);
    if(!place_sash251(pair,l->value>0?l->value:first)) return 0;
    XtVaSetValues(panes[0],XmNleftAttachment,XmATTACH_FORM,XmNtopAttachment,XmATTACH_FORM,
        XmNbottomAttachment,XmATTACH_FORM,XmNrightAttachment,XmATTACH_WIDGET,
        XmNrightWidget,pair->sash,NULL);
    XtVaSetValues(panes[1],XmNrightAttachment,XmATTACH_FORM,XmNtopAttachment,XmATTACH_FORM,
        XmNbottomAttachment,XmATTACH_FORM,XmNleftAttachment,XmATTACH_WIDGET,
        XmNleftWidget,pair->sash,NULL);
    XtInsertEventHandler(pair->sash,EnterWindowMask|ButtonPressMask|Button1MotionMask|
        ButtonReleaseMask|KeyPressMask,False,input_sash251,(XtPointer)pair,XtListHead);
    XtManageChild(pair->sash);
    XtManageChildren(panes,2);
    return 1;
}
