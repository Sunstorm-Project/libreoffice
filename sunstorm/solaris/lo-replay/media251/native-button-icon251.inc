static int paint_icon251(Widget w,struct canvas251 *c,Pixmap *owned) {
    Pixmap next=None;
    if(!XmIsLabel(w)) return 0;
    if(c) {
        XWindowAttributes attr;
        Window root=RootWindowOfScreen(XtScreen(w));
        int ok;
        if(!XGetWindowAttributes(display,root,&attr) || attr.depth!=8) return 0;
        XtVaGetValues(w,XmNcolormap,&attr.colormap,NULL);
        if(!c->begin(c->data,c->width,c->height,0,0,c->width,c->height)) return 0;
        next=XCreatePixmap(display,root,c->width,c->height,8);
        ok=next && paint_pixels251(w,next,c,attr,0,0,c->width,c->height);
        c->end(c->data);
        if(!ok) {if(next) XFreePixmap(display,next);return 0;}
        XtVaSetValues(w,XmNlabelPixmap,next,XmNlabelType,XmPIXMAP,NULL);
    } else {
        XtVaSetValues(w,XmNlabelType,XmSTRING,XmNlabelPixmap,XmUNSPECIFIED_PIXMAP,NULL);
    }
    if(*owned) XFreePixmap(display,*owned);
    *owned=next;
    return 1;
}

static int button_icon251(struct widget_binding251 *b) {
    return paint_icon251(b->w,b->state->icon,&b->icon);
}
static void free_command_icon251(Widget w,XtPointer data,XtPointer call) {
    XFreePixmap(display,(Pixmap)data);
}
static int command_icon251(Widget w,struct command251 *row) {
    Pixmap image=None;
    unsigned char type=XmSTRING;
    XtVaGetValues(w,XmNlabelType,&type,NULL);
    if(type==XmPIXMAP) XtVaGetValues(w,XmNlabelPixmap,&image,NULL);
    if(image==XmUNSPECIFIED_PIXMAP) image=None;
    if(image) XtRemoveCallback(w,XmNdestroyCallback,free_command_icon251,(XtPointer)image);
    {
        int ok=paint_icon251(w,row->icon,&image);
        if(image) XtAddCallback(w,XmNdestroyCallback,free_command_icon251,(XtPointer)image);
        return ok;
    }
}
