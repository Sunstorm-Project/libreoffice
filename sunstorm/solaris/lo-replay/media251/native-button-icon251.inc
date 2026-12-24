/* Motif 1.2 displays a pixmap OR a string. Compose both with the
   widget's current font list without losing the native mnemonic. */
static int caption_icon251(Widget w,Pixmap *image,int width,int height) {
    XmFontList fonts=NULL;
    XmString text=NULL;
    Dimension tw=0,th=0;
    Pixel fg,bg;
    GC gc;
    Pixmap composed;
    unsigned int h;
    XtVaGetValues(w,XmNlabelString,&text,XmNfontList,&fonts,
                  XmNforeground,&fg,XmNbackground,&bg,NULL);
    if(!text) return 1;
    if(fonts) XmStringExtent(fonts,text,&tw,&th);
    if(!tw || !th) {XmStringFree(text);return fonts!=NULL;}
    if(tw>8192 || th>4096) {XmStringFree(text);return 0;}
    h=height>(int)th?height:th;
    composed=XCreatePixmap(display,*image,width+5+tw,h,8);
    if(!composed) {XmStringFree(text);return 0;}
    gc=XCreateGC(display,composed,0,NULL);
    if(!gc) {XmStringFree(text);XFreePixmap(display,composed);return 0;}
    XSetForeground(display,gc,bg);
    XFillRectangle(display,composed,gc,0,0,width+5+tw,h);
    XCopyArea(display,*image,composed,gc,0,0,width,height,0,(h-height)/2);
    XSetForeground(display,gc,fg);
    XSetBackground(display,gc,bg);
    XmStringDraw(display,composed,fonts,text,gc,width+5,(h-th)/2,tw,
                 XmALIGNMENT_BEGINNING,XmSTRING_DIRECTION_L_TO_R,NULL);
    XFreeGC(display,gc);
    XmStringFree(text);
    XFreePixmap(display,*image);
    *image=composed;
    return 1;
}
static int paint_icon251(Widget w,struct canvas251 *c,Pixmap *owned,int caption) {
    Pixmap next=None;
    if(!XmIsLabel(w)) return 0;
    if(c) {
        XWindowAttributes attr={0};
        Window root=RootWindowOfScreen(XtScreen(w));
        int ok;
        if(DefaultDepthOfScreen(XtScreen(w))!=8) return 0;
        attr.visual=DefaultVisualOfScreen(XtScreen(w));
        XtVaGetValues(w,XmNcolormap,&attr.colormap,NULL);
        if(!c->begin(c->data,c->width,c->height,0,0,c->width,c->height)) return 0;
        next=XCreatePixmap(display,root,c->width,c->height,8);
        ok=next && paint_pixels251(w,next,c,attr,0,0,c->width,c->height);
        c->end(c->data);
        if(ok && caption) ok=caption_icon251(w,&next,c->width,c->height);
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
    return paint_icon251(b->w,b->state->icon,&b->icon,1);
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
        unsigned char mode=XmWORK_AREA;
        int ok;
        XtVaGetValues(XtParent(w),XmNrowColumnType,&mode,NULL);
        ok=paint_icon251(w,row->icon,&image,mode!=XmWORK_AREA && row->text && *row->text);
        if(image) XtAddCallback(w,XmNdestroyCallback,free_command_icon251,(XtPointer)image);
        return ok;
    }
}
