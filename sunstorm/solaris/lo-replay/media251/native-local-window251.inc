static EventMask local_mask251(int listeners) {
    EventMask mask=0;
    if(listeners&(1<<LOCALWINDOW251)) mask|=StructureNotifyMask;
    if(listeners&(1<<LOCALFOCUSEVENT251)) mask|=FocusChangeMask;
    if(listeners&(1<<LOCALKEY251)) mask|=KeyPressMask|KeyReleaseMask;
    if(listeners&(1<<LOCALMOUSE251)) mask|=ButtonPressMask|ButtonReleaseMask|EnterWindowMask|LeaveWindowMask;
    if(listeners&(1<<LOCALMOTION251)) mask|=PointerMotionMask;
    if(listeners&(1<<LOCALPAINT251)) mask|=ExposureMask;
    return mask;
}
static void local_event251(Widget w,XtPointer data,XEvent *e,Boolean *dispatch) {
    struct localwindow251 *p=(struct localwindow251 *)data;
    int kind,code=0,x=0,y=0,a=0,b=0,state=0;
    if(!p->owner || p->widget!=w || p->disposed) return;
    switch(e->type) {
        case ConfigureNotify:
            kind=LOCALWINDOW251;
            x=e->xconfigure.x;y=e->xconfigure.y;
            a=e->xconfigure.width;b=e->xconfigure.height;
            code=(p->x!=x || p->y!=y?1:0)|(p->width!=a || p->height!=b?2:0);
            p->x=x;p->y=y;p->width=a;p->height=b;
            break;
        case MapNotify:case UnmapNotify:
            kind=LOCALWINDOW251;code=e->type==MapNotify?4:8;break;
        case FocusIn:case FocusOut:
            kind=LOCALFOCUSEVENT251;code=e->type==FocusIn;break;
        case Expose:
            kind=LOCALPAINT251;code=e->xexpose.count;x=e->xexpose.x;y=e->xexpose.y;
            a=e->xexpose.width;b=e->xexpose.height;break;
        case KeyPress:case KeyRelease: {
            char text[8];KeySym sym=NoSymbol;
            int n=XLookupString(&e->xkey,text,sizeof(text),&sym,NULL);
            kind=LOCALKEY251;code=e->type==KeyPress;state=e->xkey.state;
            if(sym>=0xffc8 && sym<=0xffd1) sym=sun251_key(sym,XLookupKeysym(&e->xkey,2));
            a=(int)sym;b=n==1?(unsigned char)text[0]:0;break;
        }
        case ButtonPress:case ButtonRelease:
            kind=LOCALMOUSE251;code=e->type==ButtonPress?1:2;
            x=e->xbutton.x;y=e->xbutton.y;a=e->xbutton.button;state=e->xbutton.state;break;
        case EnterNotify:case LeaveNotify:
            kind=LOCALMOUSE251;code=e->type==EnterNotify?3:4;
            x=e->xcrossing.x;y=e->xcrossing.y;state=e->xcrossing.state;break;
        case MotionNotify:
            kind=LOCALMOTION251;x=e->xmotion.x;y=e->xmotion.y;state=e->xmotion.state;break;
        default:return;
    }
    p->notify(p->owner,kind,code,x,y,a,b,state);
}
static void detach_local251(struct localwindow251 *p) {
    Widget w=(Widget)p->widget;
    if(w) XtRemoveEventHandler(w,local_mask251(~0),False,local_event251,(XtPointer)p);
    p->widget=NULL;p->connection=NULL;p->xid=0;p->call=NULL;
}
static int local_op251(struct localwindow251 *p,int op) {
    Widget w=(Widget)p->widget;
    Arg args[4];int n=0;
    Position x,y;
    Dimension width,height;
    if(!w) return 0;
    switch(op) {
        case LOCALREAD251:
            XtVaGetValues(w,XmNx,&x,XmNy,&y,XmNwidth,&width,XmNheight,&height,NULL);
            p->x=x;p->y=y;p->width=width;p->height=height;
            p->xid=XtIsRealized(w)?XtWindow(w):0;
            return 1;
        case LOCALSIZE251:
            if(p->flags&1) {XtSetArg(args[n],XmNx,p->x);++n;}
            if(p->flags&2) {XtSetArg(args[n],XmNy,p->y);++n;}
            if(p->flags&4) {XtSetArg(args[n],XmNwidth,p->width);++n;}
            if(p->flags&8) {XtSetArg(args[n],XmNheight,p->height);++n;}
            if(n) XtSetValues(w,args,n);
            return 1;
        case LOCALSHOW251:
            if(p->child) {if(p->visible) XtManageChild(w);else XtUnmanageChild(w);}
            else if(XtIsRealized(w)) {if(p->visible) XtMapWidget(w);else XtUnmapWidget(w);}
            return 1;
        case LOCALENABLE251:XtSetSensitive(w,p->enabled);return 1;
        case LOCALFOCUS251:
            if(XtIsRealized(w)) {
                p->focus=0;
                if(p->child) return XmProcessTraversal(w,XmTRAVERSE_CURRENT);
                XSetInputFocus(display,XtWindow(w),RevertToParent,CurrentTime);
            }
            return 1;
        case LOCALLISTEN251:
            XtRemoveEventHandler(w,local_mask251(~0),False,local_event251,(XtPointer)p);
            if(p->listeners) XtAddEventHandler(w,local_mask251(p->listeners),False,local_event251,(XtPointer)p);
            return 1;
        case LOCALDROP251:
            detach_local251(p);
            if(p->child) XtDestroyWidget(w);
            return 1;
    }
    return 0;
}
static int attach_local251(struct widget_binding251 *b) {
    struct localwindow251 *p;
    for(p=b->state->local;p;p=p->next) {
        Widget parent=b->w;
        if(p->disposed || p->widget) continue;
        if(p->child) {
            if(XmIsFrame(parent)) parent=XtNameToWidget(parent,"work");
            if(!parent || !XtIsComposite(parent)) return 0;
            if(XmIsBulletinBoard(parent) && !XmIsForm(parent)) {
                Widget content=XtNameToWidget(parent,"content");
                if(content) parent=content;
            }
            p->widget=XtVaCreateWidget("embedded",xmDrawingAreaWidgetClass,parent,
                XmNtraversalOn,True,XmNwidth,p->width>0?p->width:1,XmNheight,p->height>0?p->height:1,NULL);
            if(XmIsForm(parent)) XtVaSetValues((Widget)p->widget,
                XmNleftAttachment,XmATTACH_FORM,XmNrightAttachment,XmATTACH_FORM,
                XmNtopAttachment,XmATTACH_FORM,XmNbottomAttachment,XmATTACH_FORM,NULL);
        } else {
            while(parent && !XtIsShell(parent)) parent=XtParent(parent);
            if(!parent) return 0;
            p->widget=parent;
        }
        p->connection=display;p->call=local_op251;
        if(p->flags) local_op251(p,LOCALSIZE251);
        if(p->listeners) local_op251(p,LOCALLISTEN251);
        if(!p->enabled) local_op251(p,LOCALENABLE251);
        if(p->child || !p->visible) local_op251(p,LOCALSHOW251);
        if(p->focus) local_op251(p,LOCALFOCUS251);
    }
    return 1;
}
