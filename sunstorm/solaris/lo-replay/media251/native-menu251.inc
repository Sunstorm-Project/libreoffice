/* Motif unposts before delivering the selected command. Release the
   transient rows only after Xt has returned from that dispatch. */
/* A menu opened by the editor receives a keyboard grab on a different
   X connection. The matching release can arrive on either connection.
   Only suppress the orphan half of that opening gesture. */
static Widget opening_pane251;
static unsigned int opening_key251;
static int opening_alt251;
static void forget_opening251(Widget pane) {
    if(opening_pane251==pane) opening_pane251=NULL;
}
struct closed_menu251 { Widget pane; struct closed_menu251 *next; };
static struct closed_menu251 *closed_menus251;
/* Posting a previously closed pane cancels deferred row destruction.
   It must retain the current opener until its release reaches Xt. */
static void reuse_pane251(Widget pane) {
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
static void forget_closed251(Widget pane,XtPointer data,XtPointer call) {
    forget_opening251(pane);
    reuse_pane251(pane);
}
static void queue_closed251(Widget pane,XtPointer data,XtPointer call) {
    struct closed_menu251 *item;
    forget_opening251(pane);
    /* Distinguish a keyboard cancellation, pointer crossing and teardown.
       No key values, labels or typed data leave the private test desktop. */
    if(menuProbe251) {
        XmAnyCallbackStruct *reason=(XmAnyCallbackStruct *)call;
        XEvent *event=reason?reason->event:NULL;
        switch(event?event->type:0) {
            case KeyPress: native_menu_stage251('P'); break;
            case KeyRelease: native_menu_stage251('L'); break;
            case ButtonPress: native_menu_stage251('B'); break;
            case ButtonRelease: native_menu_stage251('E'); break;
            case EnterNotify: case LeaveNotify: native_menu_stage251('C'); break;
            case FocusOut: native_menu_stage251('O'); break;
            case 0: native_menu_stage251('N'); break;
            default: native_menu_stage251('X'); break;
        }
        native_menu_stage251('U');
    }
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
/* Share the native two-pass lettering with dialog captions. The owner
   supplies the CDE pixels, the actual font list and a depth-matched GC. */
static void draw_insensitive251(Pixmap pix,GC gc,Dimension width,Dimension height,
        Pixel bg,Pixel fg,Pixel light,Pixel shadow,XmFontList font,
        XmString label,Dimension tw,XmString acc,Dimension aw) {
    int pass;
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
}
/* On the 8-bit GX, Motif's stipple erases most strokes of small fonts.
   Use each row's actual font and its pane's existing CDE shadow pixels.
   Leave the inactive gadget insensitive for traversal and dispatch. */
static void manage_entries251(Widget pane,Cardinal first) {
    WidgetList kids;
    Cardinal i,n;
    Dimension widest=0;
    /* Keep only insensitive captions until the accelerator column is
       known. Re-read the actual CDE resources on each activation. */
    struct caption251 {
        Widget widget;
        XmString label,acc;
        XmFontList font;
        Dimension width,height;
    } local[12],*captions=local;
    Cardinal used=0;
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
        if(!XtIsSensitive(kids[i]) && !XmIsSeparatorGadget(kids[i])) ++used;
    if(!used) goto finished;
    if(used>XtNumber(local))
        captions=(struct caption251 *)XtCalloc(used,sizeof(*captions));
    used=0;
    for(i=first;i<n;++i) {
        Widget w=kids[i];
        XmString text=NULL,acc=NULL;
        XmFontList font=NULL;
        Dimension width=0,height=0;
        int sensitive;
        if(XmIsSeparatorGadget(w)) continue;
        sensitive=XtIsSensitive(w);
        if(sensitive)
            XtVaGetValues(w,XmNfontList,&font,XmNlabelString,&text,NULL);
        else
            XtVaGetValues(w,XmNfontList,&font,XmNlabelString,&text,XmNacceleratorText,&acc,NULL);
        if(text && font) XmStringExtent(font,text,&width,&height);
        if(width>widest) widest=width;
        if(sensitive) {
            if(text) XmStringFree(text);
        } else {
            struct caption251 *slot=&captions[used++];
            slot->widget=w;slot->font=font;slot->label=text;slot->acc=acc;
            slot->width=width;slot->height=height;
        }
    }
    for(i=0;i<used;++i) {
        const struct caption251 *slot=&captions[i];
        Widget w=slot->widget;
        XmString label=slot->label,acc=slot->acc;
        XmFontList font=slot->font;
        Dimension tw=slot->width,th=slot->height,aw=0,ah=0,width,height;
        Pixmap pix;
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
        draw_insensitive251(pix,gc,width,height,bg,fg,light,shadow,font,label,tw,acc,aw);
        XtVaSetValues(w,XmNrecomputeSize,False,XmNlabelType,XmPIXMAP,XmNlabelPixmap,pix,
                      XmNlabelInsensitivePixmap,pix,XmNacceleratorText,NULL,XmNmarginRight,0,NULL);
        XtAddCallback(w,XmNdestroyCallback,free_insensitive251,(XtPointer)pix);
        bytes+=(unsigned long)width*height;
release:
        if(label) XmStringFree(label);
        if(acc) XmStringFree(acc);
    }
finished:
    if(captions!=local) XtFree((char *)captions);
    if(gc) XFreeGC(display,gc);
    if(getenv("SST251_MENU_TRACE"))
        fprintf(stderr,"menu managed rows=%u disabled_pixels=%lu\n",(unsigned)(n-first),bytes);
}
