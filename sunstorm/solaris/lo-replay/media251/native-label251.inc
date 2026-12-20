static void mnemonic251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    struct form251 *f=b->form;
    int i;
    KeySym key;
    if(!b->state || !f->layout || event->type!=KeyPress || !(event->xkey.state&Mod1Mask)) return;
    key=XLookupKeysym(&event->xkey,0);
    for(i=0;i<f->count;i++) {
        struct widgetops251 *ops=f->layout[i].ops;
        struct widget_binding251 *target;
        KeySym sym=NoSymbol;
        if(!ops || !ops->style || !ops->style->mnemonic || !ops->style->mnemonic->handle) continue;
        target=(struct widget_binding251 *)ops->style->mnemonic->handle;
        XtVaGetValues(f->widgets[i],XmNmnemonic,&sym,NULL);
        if(sym==NoSymbol) continue;
        if((key==sym || XLookupKeysym(&event->xkey,1)==sym) && XtIsSensitive(target->w) &&
           XmProcessTraversal(target->w,XmTRAVERSE_CURRENT)) {
            *dispatch=False;
            return;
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
