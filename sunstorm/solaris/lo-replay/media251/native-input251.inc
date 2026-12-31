/* SPDX-License-Identifier: MPL-2.0 */
/* Input callbacks may run a nested modal loop or destroy their own form.
   Do not touch the borrowed binding after the controller runs. */
static void sync_change251(struct form251 *,int,int);
static int input_dispatch251(struct widget_binding251 *b,struct input251 *in) {
    struct form251 *f=b->form;
    int status;
    if(!b->state || !attached_form251(f) || !f->change || f->updating || f->result!=-2)
        return 0;
    in->row=b->rowPlusOne-1;
    status=f->change(f->model,INPUT_ROW251,(const char*)in,0);
    if(!attached_form251(f)) return 1;
    if(status!=INPUT_IDLE251) sync_change251(f,1,status);
    return status==INPUT_CONSUMED251 || status<=0 ||
        !attached_form251(f) || f->result!=-2;
}
static void caret_changed251(XtPointer data,XtIntervalId *id) {
    struct widget_binding251 *b=(struct widget_binding251*)data;
    struct input251 in={0};
    XmTextPosition pos;
    if(!b->state || b->caretTimer!=*id) return;
    b->caretTimer=0;
    pos=XmIsText(b->w)?XmTextGetInsertionPosition(b->w):XmTextFieldGetInsertionPosition(b->w);
    if(pos==b->lastCaret) return;
    b->lastCaret=pos;
    in.kind=CARET251;
    input_dispatch251(b,&in);
}
static void caret_proposed251(Widget w,XtPointer data,XtPointer call) {
    struct widget_binding251 *b=(struct widget_binding251*)data;
    /* Wait until Motif has accepted the proposed position, including
       changes resulting from paste or a verify handler rejecting input. */
    if(b->state && !b->caretTimer && !b->form->updating && attached_form251(b->form))
        b->caretTimer=XtAppAddTimeOut(ctx,0,caret_changed251,data);
}
static void weld_input251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    struct widget_binding251 *b=(struct widget_binding251*)data;
    struct input251 in={0};
    KeySym sym=NoSymbol;
    int flags=b->inputFlags;
    if(!b->state || b->w!=w || !*dispatch) return;
    switch(event->type) {
    case FocusIn: case FocusOut:
        if(event->xfocus.mode==NotifyGrab || event->xfocus.mode==NotifyUngrab ||
           event->xfocus.detail==NotifyInferior) return;
        in.kind=event->type==FocusIn?ENTERFOCUS251:EXITFOCUS251;
        break;
    case MapNotify: case ConfigureNotify: {
        Dimension width,height;
        if(event->type==MapNotify) XtVaGetValues(w,XmNwidth,&width,XmNheight,&height,NULL);
        else {width=event->xconfigure.width;height=event->xconfigure.height;}
        if(b->lastWidth==width && b->lastHeight==height) return;
        b->lastWidth=in.x=width;b->lastHeight=in.y=height;
        in.kind=ALLOCATE251;
        break;
    }
    case KeyPress: case KeyRelease:
        in.state=event->xkey.state;
        in.length=XLookupString(&event->xkey,in.text,sizeof(in.text),&sym,NULL);
        if(in.length<0 || in.length>(int)sizeof(in.text)) in.length=0;
        if(sym==XK_Multi_key || sym==0x1005ff71) return;
        if(sym>=0xffc8 && sym<=0xffd1) sym=sun251_key(sym,XLookupKeysym(&event->xkey,2));
        in.key=sym;
        in.kind=event->type==KeyPress?PRESSKEY251:RELEASEKEY251;
        if(event->type==KeyPress && (flags&COMMAND251) &&
           (sym==XK_Menu || (sym==XK_F10 && (in.state&ShiftMask)))) {
            struct input251 cmd={0};
            cmd.kind=COMMAND251;
            if(input_dispatch251(b,&cmd)) {*dispatch=False;return;}
        }
        break;
    case ButtonPress: case ButtonRelease:
        in.x=event->xbutton.x;in.y=event->xbutton.y;
        in.state=event->xbutton.state;in.button=event->xbutton.button;
        if(in.button>3) return;
        if(event->type==ButtonPress) {
            if(in.button==b->pressButton &&
               event->xbutton.time-b->pressTime<=(Time)XtGetMultiClickTime(display) &&
               abs(in.x-b->pressX)<=3 && abs(in.y-b->pressY)<=3)
                b->pressCount=b->pressCount==3?1:b->pressCount+1;
            else b->pressCount=1;
            b->pressButton=in.button;b->pressTime=event->xbutton.time;
            b->pressX=in.x;b->pressY=in.y;
            in.clicks=b->pressCount;
            if(in.button==Button3 && (flags&COMMAND251)) {
                in.kind=COMMAND251;
                if(input_dispatch251(b,&in)) {*dispatch=False;return;}
            }
        } else in.clicks=b->pressCount?b->pressCount:1;
        in.kind=event->type==ButtonPress?PRESSMOUSE251:RELEASEMOUSE251;
        break;
    case MotionNotify:
        in.kind=MOVEMOUSE251;in.clicks=1;
        in.x=event->xmotion.x;in.y=event->xmotion.y;in.state=event->xmotion.state;
        break;
    default:return;
    }
    if((flags&in.kind) && input_dispatch251(b,&in)) *dispatch=False;
}
static void listen_widget251(struct widget_binding251 *b,int flags) {
    EventMask mask=0;
    Widget w=b->w;
    if(flags==b->inputFlags) return;
    if(flags&(ENTERFOCUS251|EXITFOCUS251)) mask|=FocusChangeMask;
    if(flags&ALLOCATE251) mask|=StructureNotifyMask;
    if(flags&(PRESSKEY251|COMMAND251)) mask|=KeyPressMask;
    if(flags&RELEASEKEY251) mask|=KeyReleaseMask;
    if(flags&(PRESSMOUSE251|RELEASEMOUSE251|COMMAND251)) mask|=ButtonPressMask;
    if(flags&RELEASEMOUSE251) mask|=ButtonReleaseMask;
    if(flags&MOVEMOUSE251) mask|=PointerMotionMask;
    if(mask!=b->inputMask) {
        if(b->inputMask) XtRemoveEventHandler(w,b->inputMask,False,weld_input251,(XtPointer)b);
        if(mask) XtInsertEventHandler(w,mask,False,weld_input251,(XtPointer)b,XtListHead);
        b->inputMask=mask;
    }
    if(((flags^b->inputFlags)&CARET251) && (XmIsText(w) || XmIsTextField(w))) {
        if(flags&CARET251) {
            b->lastCaret=XmIsText(w)?XmTextGetInsertionPosition(w):XmTextFieldGetInsertionPosition(w);
            XtAddCallback(w,XmNmotionVerifyCallback,caret_proposed251,(XtPointer)b);
            XtAddCallback(w,XmNvalueChangedCallback,caret_proposed251,(XtPointer)b);
        } else {
            XtRemoveCallback(w,XmNmotionVerifyCallback,caret_proposed251,(XtPointer)b);
            XtRemoveCallback(w,XmNvalueChangedCallback,caret_proposed251,(XtPointer)b);
            if(b->caretTimer) {XtRemoveTimeOut(b->caretTimer);b->caretTimer=0;}
        }
    }
    b->inputFlags=flags;
}
static void listen_form251(struct form251 *f) {
    int i,keys=PRESSKEY251|RELEASEKEY251;
    int root=f->rootOps?f->rootOps->inputFlags:0;
    if(f->rootOps && f->rootOps->handle)
        listen_widget251((struct widget_binding251*)f->rootOps->handle,root&~INITIAL251);
    for(i=0;i<f->count;i++) {
        struct widgetops251 *ops=f->layout[i].ops;
        int parent,flags;
        if(!ops || !ops->handle) continue;
        flags=ops->inputFlags&~INITIAL251;
        if(f->items[i].kind!=CANVAS251) {
            flags|=root&keys;
            parent=f->layout[i].parent;
            while(parent>=0 && parent<i) {
                struct widgetops251 *ancestor=f->layout[parent].ops;
                int next=f->layout[parent].parent;
                if(ancestor) flags|=ancestor->inputFlags&keys;
                if(next>=parent) break;
                parent=next;
            }
        }
        listen_widget251((struct widget_binding251*)ops->handle,flags);
    }
}
