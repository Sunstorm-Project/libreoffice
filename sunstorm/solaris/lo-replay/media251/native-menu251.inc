/* Motif unposts before delivering the selected command. Release the
   transient rows only after Xt has returned from that dispatch. */
struct closed_menu251 { Widget pane; struct closed_menu251 *next; };
static struct closed_menu251 *closed_menus251;
static void forget_closed251(Widget pane,XtPointer data,XtPointer call) {
    struct closed_menu251 **pos=&closed_menus251;
    while(*pos) {
        struct closed_menu251 *item=*pos;
        if(item->pane==pane) {
            *pos=item->next;
            XtFree((char*)item);
            return;
        }
        pos=&item->next;
    }
}
static void queue_closed251(Widget pane,XtPointer data,XtPointer call) {
    struct closed_menu251 *item;
    for(item=closed_menus251;item;item=item->next) if(item->pane==pane) return;
    item=(struct closed_menu251*)XtMalloc(sizeof(*item));
    item->pane=pane;
    item->next=closed_menus251;
    closed_menus251=item;
}
static void clear_entries251(Widget pane) {
    WidgetList kids;
    Cardinal n;
    XtVaGetValues(pane,XmNchildren,&kids,XmNnumChildren,&n,NULL);
    if(!n) return;
    if(getenv("SST251_MENU_TRACE")) fprintf(stderr,"menu released rows=%u\n",(unsigned)n);
    XtUnmanageChildren(kids,n);
    while(n) {
        Widget child=kids[--n];
        if(XmIsCascadeButton(child)) {
            Widget sub=NULL;
            XtVaGetValues(child,XmNsubMenuId,&sub,NULL);
            if(sub) {
                forget_closed251(sub,NULL,NULL);
                XtVaSetValues(child,XmNsubMenuId,NULL,NULL);
                clear_entries251(sub);
                XtDestroyWidget(sub);
            }
        }
        XtDestroyWidget(child);
    }
}
static void drain_menus251(void) {
    while(closed_menus251) {
        Widget pane=closed_menus251->pane;
        forget_closed251(pane,NULL,NULL);
        clear_entries251(pane);
    }
}
static void free_insensitive251(Widget w,XtPointer data,XtPointer call) {
    XFreePixmap(XtDisplayOfObject(w),(Pixmap)data);
}
/* On the 8-bit GX, Motif's stipple erases most strokes of small fonts.
   Use each row's actual font and its pane's existing CDE shadow pixels.
   Leave the inactive gadget insensitive for traversal and dispatch. */
static void manage_entries251(Widget pane,Cardinal first) {
    WidgetList kids;
    Cardinal i,n;
    Dimension widest=0;
    /* Reuse metrics within this negotiation only. Font changes on later
       activations must be reflected. Larger panes retain the same layout. */
    Dimension widths[64],heights[64];
    Pixel bg,shadow,light,fg;
    int depth=0;
    GC gc=NULL;
    unsigned long bytes=0;
    XtVaGetValues(pane,XmNchildren,&kids,XmNnumChildren,&n,XmNdepth,&depth,
        XmNbackground,&bg,XmNbottomShadowColor,&shadow,XmNtopShadowColor,&light,
        XmNforeground,&fg,NULL);
    if(n<=first) return;
    /* Let RowColumn negotiate the shortcut column once with the real
       labels. Including a whole gadget width in the disabled caption
       reserves the accelerator column twice. */
    XtManageChildren(kids+first,n-first);
    for(i=first;i<n;++i)
        if(!XtIsSensitive(kids[i]) && !XmIsSeparatorGadget(kids[i])) break;
    if(i==n) goto finished;
    for(i=first;i<n;++i) {
        XmString text=NULL;
        XmFontList font=NULL;
        Dimension width=0,height=0;
        if(XmIsSeparatorGadget(kids[i])) continue;
        XtVaGetValues(kids[i],XmNfontList,&font,XmNlabelString,&text,NULL);
        if(text && font) XmStringExtent(font,text,&width,&height);
        if(text) XmStringFree(text);
        if(i-first<64) {widths[i-first]=width;heights[i-first]=height;}
        if(width>widest) widest=width;
    }
    for(i=first;i<n;++i) {
        Widget w=kids[i];
        XmString label=NULL,acc=NULL;
        XmFontList font=NULL;
        Dimension tw=0,th=0,aw=0,ah=0,width,height;
        Pixmap pix;
        int pass;
        if(XtIsSensitive(w) || XmIsSeparatorGadget(w)) continue;
        XtVaGetValues(w,XmNfontList,&font,XmNlabelString,&label,XmNacceleratorText,&acc,NULL);
        if(label && font) {
            if(i-first<64) {tw=widths[i-first];th=heights[i-first];}
            else XmStringExtent(font,label,&tw,&th);
        }
        if(acc && font) XmStringExtent(font,acc,&aw,&ah);
        if(!tw || !th || tw>8192 || aw>8192 || th>1024 || ah>1024) goto release;
        width=tw+1;
        height=(th>ah?th:ah)+1;
        /* Motif 1.2 LABELG_ACC_PAD is 15. Use the public font metrics
           instead of reading toolkit-private gadget storage. */
        if(aw && widest<=8192) width=widest+15+aw+1;
        else if(aw) goto release;
        pix=XCreatePixmap(display,RootWindowOfScreen(XtScreen(pane)),width,height,depth);
        if(!gc) gc=XCreateGC(display,pix,0,NULL);
        XSetForeground(display,gc,bg);
        XFillRectangle(display,pix,gc,0,0,width,height);
        XSetBackground(display,gc,bg);
        for(pass=1;pass>=0;--pass) {
            XSetForeground(display,gc,pass?light:(shadow==bg?fg:shadow));
            XmStringDraw(display,pix,font,label,gc,pass,pass,tw,
                         XmALIGNMENT_BEGINNING,XmSTRING_DIRECTION_L_TO_R,NULL);
            if(aw) XmStringDraw(display,pix,font,acc,gc,width-aw-1+pass,pass,aw,
                         XmALIGNMENT_BEGINNING,XmSTRING_DIRECTION_L_TO_R,NULL);
        }
        XtVaSetValues(w,XmNrecomputeSize,False,XmNlabelType,XmPIXMAP,XmNlabelPixmap,pix,
                      XmNlabelInsensitivePixmap,pix,XmNacceleratorText,NULL,XmNmarginRight,0,NULL);
        XtAddCallback(w,XmNdestroyCallback,free_insensitive251,(XtPointer)pix);
        bytes+=(unsigned long)width*height;
release:
        if(label) XmStringFree(label);
        if(acc) XmStringFree(acc);
    }
finished:
    if(gc) XFreeGC(display,gc);
    if(getenv("SST251_MENU_TRACE"))
        fprintf(stderr,"menu managed rows=%u disabled_pixels=%lu\n",(unsigned)(n-first),bytes);
}
