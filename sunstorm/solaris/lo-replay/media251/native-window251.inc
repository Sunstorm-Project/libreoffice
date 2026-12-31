/* dtwm places the outer frame. Saving the client origin instead adds
   the title bar and border again each time a dialog page is rebuilt. */
static int frame_origin251(Window window,int *x,int *y) {
    Window root,parent,*children;
    unsigned int count;
    XWindowAttributes attr;
    for(;;) {
        children=NULL;
        if(!XQueryTree(display,window,&root,&parent,&children,&count)) return 0;
        if(children) XFree(children);
        if(parent==root) break;
        if(!parent || parent==window) return 0;
        window=parent;
    }
    if(!XGetWindowAttributes(display,window,&attr)) return 0;
    *x=attr.x;
    *y=attr.y;
    return 1;
}

static int invoke_window251(void *ptr,int op) {
    struct form_session251 *s=(struct form_session251 *)ptr;
    struct window251 *v=s->window;
    Widget shell=s->shell;
    Dimension width,height;
    int px,py,sw,sh;
    Window child;
    if(!v || !shell || !XtIsRealized(shell)) return 0;
    XtVaGetValues(shell,XtNwidth,&width,XtNheight,&height,NULL);
    sw=WidthOfScreen(XtScreen(shell));sh=HeightOfScreen(XtScreen(shell));
    switch(op) {
    case WREAD251:
        if(!frame_origin251(XtWindow(shell),&v->x,&v->y)) return 0;
        v->placed=1;
        /* fall through */
    case WREADSIZE251:
        v->width=width;v->height=height;
        return 1;
    case WPLACE251:
        px=v->placed?v->x:(sw-width)/2;
        py=v->placed?v->y:(sh-height)/2;
        if(v->center && s->parent) {
            XWindowAttributes a;
            int rx,ry;
            if(!XGetWindowAttributes(display,s->parent,&a) ||
               !XTranslateCoordinates(display,s->parent,a.root,0,0,&rx,&ry,&child)) return 0;
            px=rx+(a.width-width)/2;py=ry+(a.height-height)/2;
        }
        if(px+width>sw) px=sw-width;
        if(py+height>sh) py=sh-height;
        XtVaSetValues(shell,XtNx,px<0?0:px,XtNy,py<0?0:py,NULL);
        return 1;
    case WSIZE251: {
        XtWidgetGeometry preferred;
        int w=v->width,h=v->height;
        memset(&preferred,0,sizeof(preferred));
        XtQueryGeometry(s->board,NULL,&preferred);
        if(w<=0) w=(preferred.request_mode&CWWidth)?preferred.width:width;
        if(h<=0) h=(preferred.request_mode&CWHeight)?preferred.height:height;
        if(w>sw-16) w=sw-16;
        if(h>sh-48) h=sh-48;
        if(w<=0 || h<=0) return 0;
        XtVaSetValues(shell,XtNwidth,w,XtNheight,h,NULL);
        return !v->track || invoke_window251(s,WPLACE251);
    }
    case WFOCUS251: {
        Window focus;
        int revert;
        XGetInputFocus(display,&focus,&revert);
        if(focus==None || focus==PointerRoot) return 0;
        if(focus==XtWindow(shell)) return 1;
        {
            Widget target=XtWindowToWidget(display,focus);
            while(target && target!=shell) target=XtParent(target);
            return target==shell;
        }
    }
    case WPRESENT251:
        XMapRaised(display,XtWindow(shell));XFlush(display);return 1;
    case WCOLLAPSE251: return collapse251(s,0);
    case WRESTORE251: return collapse251(s,1);
    case WMODAL251:
        if(s->collapsed) return 1;
        if(v->modal && !s->grabbed) {XtAddGrab(shell,True,False);s->grabbed=1;}
        if(!v->modal && s->grabbed) {XtRemoveGrab(shell);s->grabbed=0;}
        return 1;
    }
    return 0;
}
