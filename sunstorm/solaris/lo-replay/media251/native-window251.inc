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
    if(s->embedded) {
        if(op==WREMEMBER251) return remember_form251(&s->f);
        if(op!=WSIZE251 || v->width<=0 || v->width>32767 ||
           v->height<=0 || v->height>32767) return 0;
        XtVaSetValues(shell,XtNwidth,v->width,XtNheight,v->height,NULL);
        XFlush(display);
        return 1;
    }
    if(op==WREMOUNT251) {
        if(s->f.result==-2) s->f.result=REMOUNT251;
        return 1;
    }
    if(op==WRESPONSE251) {
        if(s->f.result!=-2 && s->f.result!=REMOUNT251 && s->f.result!=RESPONDED251) return 0;
        s->f.result=RESPONDED251;
        return 1;
    }
    if(op==WDEFAULT251) {
        int i=v->buttonIndex;
        if(!s->board || i < -1 || i>=s->f.count || (i>=0 && s->f.items[i].kind!=ACTION251))
            return 0;
        XtVaSetValues(s->board,XmNdefaultButton,i<0?NULL:s->f.widgets[i],NULL);
        return 1;
    }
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
        /* Readback for get_size() must not become a future request. */
        s->requestedWidth=w;
        s->requestedHeight=h;
        memset(&preferred,0,sizeof(preferred));
        XtQueryGeometry(s->board,NULL,&preferred);
        if(w<=0) w=(preferred.request_mode&CWWidth)?preferred.width:width;
        if(h<=0) h=(preferred.request_mode&CWHeight)?preferred.height:height;
        if(w>sw-16) w=sw-16;
        if(h>sh-48) h=sh-48;
        if(w<=0 || h<=0) return 0;
        XtVaSetValues(shell,XtNwidth,w,XtNheight,h,NULL);
        if(!v->track || !v->center) return 1;
        XtVaGetValues(shell,XtNwidth,&width,XtNheight,&height,NULL);
        s->clientWidth=width;s->clientHeight=height;
        return invoke_window251(s,WPLACE251);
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
        if(s->hidden && !map_session251(shell,1)) return 0;
        XMapRaised(display,XtWindow(shell));XFlush(display);return 1;
    case WCOLLAPSE251: return collapse251(s,0);
    case WRESTORE251: return collapse251(s,1);
    case WMODAL251:
        modal_grab251(s,v->modal && !s->collapsed && !s->hidden);
        return 1;
    }
    return 0;
}

/* dtwm groups a transient with its document, including nested dialogs.
   The document owns the pixmaps. Borrow their XIDs, never duplicate the
   image or allocate another set of colours in the shared CDE colormap. */
static void inherit_desktop251(Widget shell,Window parent) {
    XWMHints *hints=XGetWMHints(display,parent);
    Window group=parent;
    if(hints) {
        if((hints->flags&WindowGroupHint) && hints->window_group)
            group=hints->window_group;
        if((hints->flags&IconPixmapHint) && hints->icon_pixmap) {
            XtVaSetValues(shell,XtNiconPixmap,hints->icon_pixmap,NULL);
            if((hints->flags&IconMaskHint) && hints->icon_mask)
                XtVaSetValues(shell,XtNiconMask,hints->icon_mask,NULL);
        }
        XFree(hints);
    }
    XtVaSetValues(shell,XtNwindowGroup,group,NULL);
}

/* Geometry negotiation may finish after mapping. Only a real size change
   requires placement. Moving the shell must not generate a configure loop. */
static void dialog_geometry251(Widget shell,XtPointer data,XEvent *event,Boolean *dispatch) {
    struct form_session251 *s=(struct form_session251 *)data;
    Dimension width,height;
    (void)dispatch;
    if(event->type!=ConfigureNotify || !s->window || s->window->session!=s ||
       event->xconfigure.window!=XtWindow(shell)) return;
    XtVaGetValues(shell,XtNwidth,&width,XtNheight,&height,NULL);
    if(s->clientWidth==width && s->clientHeight==height) return;
    s->clientWidth=width;s->clientHeight=height;
    if(s->window->track && s->window->center && !s->collapsed &&
       !invoke_window251(s,WPLACE251)) {
        fprintf(stderr,"weld251 cannot center resized dialog on parent\n");
        s->f.result=-1;
    }
}
