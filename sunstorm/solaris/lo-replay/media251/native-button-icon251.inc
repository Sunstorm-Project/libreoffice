/* Motif 1.2 displays a pixmap OR a string. Allocate the final label
   once and paint the icon directly at its centered origin. */
static Pixmap render_icon251(Widget w,struct canvas251 *c,int caption,
                             const struct paint_target251 *attr,struct paint_cache251 *paint) {
    XmFontList fonts=NULL;
    XmString text=NULL;
    Dimension tw=0,th=0;
    Pixmap pix=None;
    const int iconWidth=c->width,iconHeight=c->height;
    int width=iconWidth,height=iconHeight;
    if(width<1 || height<1 || width>32767 || height>32767) return None;
    if(caption) {
        XtVaGetValues(w,XmNlabelString,&text,XmNfontList,&fonts,NULL);
        if(text) {
            if(!fonts) goto done;
            XmStringExtent(fonts,text,&tw,&th);
            if(tw && th) {
                if(tw>8192 || th>4096 || width+5+tw>32767) goto done;
                width+=5+tw;
                if(th>height) height=th;
            }
        }
    }
    if(!c->begin(c->data,iconWidth,iconHeight,0,0,iconWidth,iconHeight)) goto done;
    pix=XCreatePixmap(display,RootWindowOfScreen(XtScreen(w)),width,height,8);
    if(pix && !paint->gc) paint->gc=XCreateGC(display,pix,0,NULL);
    if(pix && paint->gc && width!=iconWidth) {
        XSetForeground(display,paint->gc,paint->background);
        XFillRectangle(display,pix,paint->gc,0,0,width,height);
    }
    if(pix && (!paint->gc || !paint_at251(pix,c,attr,0,0,iconWidth,iconHeight,
                                          0,(height-iconHeight)/2,paint))) {
        XFreePixmap(display,pix);
        pix=None;
    }
    c->end(c->data);
    if(pix && width!=iconWidth) {
        XSetForeground(display,paint->gc,paint->foreground);
        XSetBackground(display,paint->gc,paint->background);
        XmStringDraw(display,pix,fonts,text,paint->gc,iconWidth+5,(height-th)/2,tw,
                     XmALIGNMENT_BEGINNING,XmSTRING_DIRECTION_L_TO_R,NULL);
    }
done:
    if(text) XmStringFree(text);
    return pix;
}
static int paint_batch251(Widget w,struct canvas251 *c,Pixmap *owned,int caption,struct icon_batch251 *batch) {
    Pixmap next=None;
    if(!XmIsLabel(w)) return 0;
    if(c) {
        struct paint_target251 attr;
        Pixel bg,fg;
        if(DefaultDepthOfScreen(XtScreen(w))!=8) return 0;
        attr.visual=DefaultVisualOfScreen(XtScreen(w));
        XtVaGetValues(w,XmNcolormap,&attr.colormap,XmNbackground,&bg,XmNforeground,&fg,NULL);
        if(batch->screen!=XtScreen(w) || batch->map!=attr.colormap) {
            end_paint251(&batch->paint);
            init_icons251(batch);
            batch->screen=XtScreen(w);
            batch->map=attr.colormap;
        } else if(batch->paint.ready && batch->paint.background!=bg) {
            /* Blended pixels depend on the widget background. */
            memset(batch->paint.keys,0,sizeof(batch->paint.keys));
        }
        batch->paint.background=bg;
        batch->paint.foreground=fg;
        next=render_icon251(w,c,caption,&attr,&batch->paint);
        if(!next) return 0;
        XtVaSetValues(w,XmNlabelPixmap,next,XmNlabelType,XmPIXMAP,NULL);
    } else {
        XtVaSetValues(w,XmNlabelType,XmSTRING,XmNlabelPixmap,XmUNSPECIFIED_PIXMAP,NULL);
    }
    if(*owned) XFreePixmap(display,*owned);
    *owned=next;
    return 1;
}

static int paint_icon251(Widget w,struct canvas251 *c,Pixmap *owned,int caption) {
    struct icon_batch251 batch;
    int ok;
    init_icons251(&batch);
    ok=paint_batch251(w,c,owned,caption,&batch);
    end_paint251(&batch.paint);
    return ok;
}
static int button_icon251(struct widget_binding251 *b) {
    return paint_icon251(b->w,b->state->icon,&b->icon,1);
}
static void free_command_icon251(Widget w,XtPointer data,XtPointer call) {
    XFreePixmap(display,(Pixmap)data);
}
static int batch_icon251(Widget w,struct command251 *row,struct icon_batch251 *batch) {
    Pixmap image=None;
    unsigned char type=XmSTRING;
    XtVaGetValues(w,XmNlabelType,&type,XmNlabelPixmap,&image,NULL);
    if(type!=XmPIXMAP || image==XmUNSPECIFIED_PIXMAP) image=None;
    if(image) XtRemoveCallback(w,XmNdestroyCallback,free_command_icon251,(XtPointer)image);
    {
        unsigned char mode=XmWORK_AREA;
        int ok;
        XtVaGetValues(XtParent(w),XmNrowColumnType,&mode,NULL);
        ok=paint_batch251(w,row->icon,&image,mode!=XmWORK_AREA && row->text && *row->text,batch);
        if(image) XtAddCallback(w,XmNdestroyCallback,free_command_icon251,(XtPointer)image);
        return ok;
    }
}
static int command_icon251(Widget w,struct command251 *row) {
    struct icon_batch251 batch;
    int ok;
    init_icons251(&batch);
    ok=batch_icon251(w,row,&batch);
    end_paint251(&batch.paint);
    return ok;
}
