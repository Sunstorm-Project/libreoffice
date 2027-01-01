/* Motif 1.2 stipples insensitive text on 8-bit screens. Keep the actual
   widget insensitive, including its traversal and toggle semantics.
   Only the label image is ours. Never take ownership of an icon. */
struct dim_caption251 {
    XmString text;
    Pixmap pix;
    Boolean recompute;
};
static void set_caption251(Widget w,Pixmap pix,Boolean recompute) {
    Arg args[6];
    Cardinal n=0;
    XtSetArg(args[n],XmNrecomputeSize,recompute); ++n;
    XtSetArg(args[n],XmNlabelType,pix==XmUNSPECIFIED_PIXMAP?XmSTRING:XmPIXMAP); ++n;
    XtSetArg(args[n],XmNlabelPixmap,pix); ++n;
    XtSetArg(args[n],XmNlabelInsensitivePixmap,pix); ++n;
    if(XmIsToggleButton(w)) {
        XtSetArg(args[n],XmNselectPixmap,pix); ++n;
        XtSetArg(args[n],XmNselectInsensitivePixmap,pix); ++n;
    }
    XtSetValues(w,args,n);
}
static void release_caption251(struct widget_binding251 *b,int restore) {
    struct dim_caption251 *old=b->dim;
    if(!old) return;
    b->dim=NULL;
    /* Option gadgets can already have been destroyed with their parent. */
    if(restore) set_caption251(b->caption,XmUNSPECIFIED_PIXMAP,old->recompute);
    XFreePixmap(display,old->pix);
    XmStringFree(old->text);
    XtFree((char *)old);
}
static int refresh_caption251(struct widget_binding251 *b,int styleChanged) {
    Widget w=b->caption;
    struct dim_caption251 *current=b->dim;
    XmString text=NULL;
    XmFontList font=NULL;
    Dimension width=0,height=0;
    unsigned char type=XmSTRING;
    Pixel bg,fg,light,shadow;
    int depth=0;
    Pixmap pix,installed=XmUNSPECIFIED_PIXMAP;
    GC gc;
    if(!w) return 1;
    if(XtIsSensitive(b->w) || b->icon) {
        release_caption251(b,1);
        return 1;
    }
    XtVaGetValues(w,XmNlabelType,&type,XmNlabelString,&text,XmNfontList,&font,NULL);
    if(!text || (!current && type!=XmSTRING)) {
        if(text) XmStringFree(text);
        release_caption251(b,1);
        return 1;
    }
    if(current && !styleChanged && XmStringCompare(current->text,text)) {
        /* Motif may copy the selected item's resources again, even
           when the selection text is unchanged. Reuse the live image. */
        if(w!=b->w && type==XmPIXMAP)
            XtVaGetValues(w,XmNlabelInsensitivePixmap,&installed,NULL);
        if(type!=XmPIXMAP || (w!=b->w && installed!=current->pix))
            set_caption251(w,current->pix,False);
        XmStringFree(text);
        return 1;
    }
    if(font) XmStringExtent(font,text,&width,&height);
    if(font && !width) {
        XmStringFree(text);
        release_caption251(b,1);
        return 1;
    }
    XtVaGetValues(b->w,XmNdepth,&depth,XmNbackground,&bg,XmNforeground,&fg,
                  XmNtopShadowColor,&light,XmNbottomShadowColor,&shadow,NULL);
    if(!width || !height || width>8192 || height>1024 || !depth) {
        XmStringFree(text);
        return 0;
    }
    pix=XCreatePixmap(display,RootWindowOfScreen(XtScreen(b->w)),width+1,height+1,depth);
    gc=XCreateGC(display,pix,0,NULL);
    draw_insensitive251(pix,gc,width+1,height+1,bg,fg,light,shadow,font,text,width,NULL,0);
    XFreeGC(display,gc);
    if(!current) {
        current=b->dim=(struct dim_caption251 *)XtCalloc(1,sizeof(*current));
        XtVaGetValues(w,XmNrecomputeSize,&current->recompute,NULL);
    }
    set_caption251(w,pix,False);
    if(current->pix) XFreePixmap(display,current->pix);
    if(current->text) XmStringFree(current->text);
    current->pix=pix;
    current->text=text;
    return 1;
}
static int form_caption251(struct form251 *f,int i) {
    struct widgetops251 *ops=f->layout?f->layout[i].ops:NULL;
    struct widget_binding251 *b=ops?ops->handle:NULL;
    if(!b || !b->w) return 1;
    if(!b->caption) {
        switch(f->items[i].kind) {
        case LABEL251: case CHECK251: case RADIO251: case TOGGLE251:
        case ACTION251: case LINK251: case PUSH251:
            if(XmIsLabel(b->w)) b->caption=b->w;
            break;
        case COMBO251:
            if(XmIsRowColumn(b->w)) b->caption=XmOptionButtonGadget(b->w);
            break;
        }
    }
    return refresh_caption251(b,0);
}
static void mnemonic251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    struct form251 *f=b->form;
    int i;
    KeySym key;
    if(!*dispatch || !b->state || !f->layout || event->type!=KeyPress) return;
    /* Reuse the bound control's key handler. Only page shortcuts walk
       the ancestor chain, starting at the innermost visible notebook. */
    if((event->xkey.state&(ControlMask|Mod1Mask))==ControlMask) {
        int step=book_direction251(XLookupKeysym(&event->xkey,0),event->xkey.state,0);
        if(!step) return;
        for(i=b->rowPlusOne-1;i>=0 && i<f->count;) {
            int parent;
            if(f->items[i].kind==BOOK251 && !f->layout[i].hidden && f->layout[i].count>1) {
                if(book_step251(f,i,step,0)) *dispatch=False;
                return;
            }
            parent=f->layout[i].parent;
            if(parent>=i) return;
            i=parent;
        }
        return;
    }
    if(!(event->xkey.state&Mod1Mask)) return;
    key=XLookupKeysym(&event->xkey,0);
    for(i=0;i<f->count;i++) {
        struct widgetops251 *ops=f->layout[i].ops;
        struct widget_binding251 *target;
        KeySym sym=NoSymbol;
        if(!ops || !ops->style || !ops->style->mnemonic || !ops->style->mnemonic->handle) continue;
        target=(struct widget_binding251 *)ops->style->mnemonic->handle;
        XtVaGetValues(f->widgets[i],XmNmnemonic,&sym,NULL);
        if(sym==NoSymbol) continue;
        if((key==sym || XLookupKeysym(&event->xkey,1)==sym) && XtIsSensitive(target->w)) {
            if(target->inputFlags&MNEMONIC251) {
                struct input251 input={0};
                input.kind=MNEMONIC251;
                if(input_dispatch251(target,&input)) {*dispatch=False;return;}
            }
            if(XmProcessTraversal(target->w,XmTRAVERSE_CURRENT)) {
                *dispatch=False;
                return;
            }
        }
    }
}
/* X core font advances are additive. Measure the prefix once, then
   advance only from the preceding probe. Restart at a wrapped word. */
static void wrap_text251(XFontStruct *font,char *text,int limit) {
    char *from=text,*last=NULL,*p;
    long width=0;
    for(p=text;*p;p++) {
        if(*p=='\n') {last=NULL;from=p+1;width=0;continue;}
        if(*p==' ') last=p;
        if(!last) continue;
        width+=XTextWidth(font,from,p-from+1);
        from=p+1;
        if(width>limit) {
            *last='\n';from=last+1;last=NULL;width=0;
        }
    }
}
static void wrap_label251(Widget w,const char *source,int requested) {
    XmFontList list=NULL;
    XmFontContext context;
    XmStringCharSet tag=NULL;
    XFontStruct *font=NULL;
    int limit=requested>0?requested:WidthOfScreen(XtScreen(w))/2;
    char *text;
    XtVaGetValues(w,XmNfontList,&list,NULL);
    if(!list || !XmFontListInitFontContext(&context,list)) return;
    if(XmFontListGetNextFont(context,&tag,&font)) XtFree(tag);
    XmFontListFreeFontContext(context);
    if(!font) return;
    text=XtNewString(source);
    wrap_text251(font,text,limit);
    label251(w,text);
    XtFree(text);
}
