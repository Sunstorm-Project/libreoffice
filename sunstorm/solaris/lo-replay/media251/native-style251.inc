/* This state belongs to the Xt binding. Never keep a font allocated after
   the control that uses it has been destroyed. */
struct font_binding251 {
    XmFontList original;
    XFontStruct *font;
    char *pattern;
};
static void release_font251(struct font_binding251 *b) {
    if(!b) return;
    if(b->original) XmFontListFree(b->original);
    if(b->font) XFreeFont(display,b->font);
    if(b->pattern) XtFree(b->pattern);
    XtFree((char *)b);
}
#include <X11/Xatom.h>
static XFontStruct *load_style_font251(Widget w,struct font_binding251 *b,const char *pattern) {
    XmFontList list=NULL;
    XmFontContext context;
    XmStringCharSet charset=NULL;
    XFontStruct *source=NULL,*result=NULL;
    unsigned long family;
    char *name,*spec;
    if(pattern[0]!='@') return XLoadQueryFont(display,pattern);
    if(b) list=b->original;
    else XtVaGetValues(w,XmNfontList,&list,NULL);
    if(!list || !XmFontListInitFontContext(&context,list)) return NULL;
    if(XmFontListGetNextFont(context,&charset,&source)) XtFree(charset);
    XmFontListFreeFontContext(context);
    if(!source || !XGetFontProperty(source,XA_FAMILY_NAME,&family)) return NULL;
    name=XGetAtomName(display,family);
    if(!name) return NULL;
    if(strlen(name)<128 && !strpbrk(name,"-*?")) {
        spec=XtMalloc(strlen(pattern)+strlen(name)+4);
        strcpy(spec,"-*-");strcat(spec,name);strcat(spec,pattern+1);
        result=XLoadQueryFont(display,spec);
        XtFree(spec);
    }
    XFree(name);
    return result;
}
static int font251(Widget w,struct font_binding251 **slot,const char *pattern) {
    struct font_binding251 *b=*slot;
    XFontStruct *font;
    XmFontList list=NULL;
    if(!pattern) {
        if(b) {XtVaSetValues(w,XmNfontList,b->original,NULL);release_font251(b);*slot=NULL;}
        return 1;
    }
    if(b && b->pattern && !strcmp(pattern,b->pattern)) return 1;
    font=load_style_font251(w,b,pattern);
    if(!font) return 0;
    if(!b) {
        XtVaGetValues(w,XmNfontList,&list,NULL);
        if(!list) {XFreeFont(display,font);return 0;}
        *slot=b=(struct font_binding251 *)XtCalloc(1,sizeof(*b));
        b->original=XmFontListCopy(list);
    }
    list=XmFontListCreate(font,XmFONTLIST_DEFAULT_TAG);
    if(!list) {XFreeFont(display,font);return 0;}
    XtVaSetValues(w,XmNfontList,list,NULL);
    XmFontListFree(list);
    if(b->font) XFreeFont(display,b->font);
    if(b->pattern) XtFree(b->pattern);
    b->font=font;b->pattern=XtNewString(pattern);
    return 1;
}
static void overwrite251(Widget w,XtPointer data,XtPointer call) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    XmTextVerifyCallbackStruct *v=(XmTextVerifyCallbackStruct *)call;
    if(!b->state || (b->state->edit && b->state->edit->stage) || !b->state->style || !b->state->style->overwrite ||
       !v || !v->event || v->event->type!=KeyPress || !v->text || v->text->length<=0 ||
       v->startPos!=v->endPos || b->form->updating) return;
    v->endPos=v->startPos+v->text->length;
    if(v->endPos>XmTextFieldGetLastPosition(w)) v->endPos=XmTextFieldGetLastPosition(w);
}
static void hint251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    struct style251 *s;
    XmFontList fonts=NULL;
    XmString text;
    Dimension width,height,margin,shadow,highlight,h;
    Pixel shadowColor;
    XGCValues values;
    GC gc;
    if(!b->state || !(s=b->state->style) || !s->hint || !*s->hint || !XtIsRealized(w)) return;
    if(event->type==FocusIn || event->type==FocusOut) {
        if(!XmTextFieldGetLastPosition(w)) XClearArea(display,XtWindow(w),0,0,0,0,True);
        return;
    }
    if(event->type!=Expose || event->xexpose.count || XmGetFocusWidget(w)==w ||
       XmTextFieldGetLastPosition(w)) return;
    XtVaGetValues(w,XmNfontList,&fonts,XmNwidth,&width,XmNheight,&height,XmNmarginWidth,&margin,
        XmNshadowThickness,&shadow,XmNhighlightThickness,&highlight,XmNbottomShadowColor,&shadowColor,NULL);
    margin+=shadow+highlight;
    if(!fonts || width<=2*margin) return;
    text=XmStringCreateLtoR((char *)s->hint,XmFONTLIST_DEFAULT_TAG);
    h=XmStringHeight(fonts,text);
    values.foreground=shadowColor;
    gc=XtGetGC(w,GCForeground,&values);
    {
        XRectangle clip;
        clip.x=margin;clip.y=shadow+highlight;clip.width=width-2*margin;
        clip.height=height>2*clip.y?height-2*clip.y:0;
        XmStringDraw(display,XtWindow(w),fonts,text,gc,margin,height>h?(height-h)/2:0,
            clip.width,XmALIGNMENT_BEGINNING,XmSTRING_DIRECTION_L_TO_R,&clip);
    }
    XtReleaseGC(w,gc);
    XmStringFree(text);
}
/* Use the CDE widget resources, never allocate application theme cells. */
static int read_ink251(Widget w,Pixel fg,Pixel bg,XColor colors[5]) {
    Colormap map;
    colors[0].pixel=fg;
    colors[4].pixel=bg;
    XtVaGetValues(w,XmNcolormap,&map,XmNhighlightColor,&colors[1].pixel,
        XmNbottomShadowColor,&colors[2].pixel,XmNtopShadowColor,&colors[3].pixel,NULL);
    return XQueryColors(display,map,colors,5);
}
static Pixel choose_ink251(const XColor colors[5],int rgb) {
    Pixel best=colors[0].pixel;
    int score=1000000,i;
    for(i=0;i<4;i++) {
        int r=colors[i].red>>8,g=colors[i].green>>8,b=colors[i].blue>>8;
        int contrast=abs(3*(r-(colors[4].red>>8))+6*(g-(colors[4].green>>8))+b-(colors[4].blue>>8));
        int dr=r-(rgb>>16),dg=g-((rgb>>8)&255),db=b-(rgb&255);
        int cost=dr*dr+dg*dg+db*db;
        if((!i || contrast>=800) && cost<score) {score=cost;best=colors[i].pixel;}
    }
    return best;
}
static Pixel desktop_ink251(Widget w,Pixel fg,Pixel bg,int rgb) {
    XColor colors[5];
    return read_ink251(w,fg,bg,colors)?choose_ink251(colors,rgb):fg;
}
static int style_widget251(struct widget_binding251 *b) {
    struct style251 *s=b->state->style;
    Widget w=b->w;
    if(!s) return 0;
    if(s->caption && XmIsScale(w)) {
        XmString text=XmStringCreateLtoR((char *)s->caption,XmFONTLIST_DEFAULT_TAG);
        XtVaSetValues(w,XmNtitleString,text,NULL);
        XmStringFree(text);
    }
    if((s->pattern || b->font) && !font251(w,&b->font,s->pattern)) return 0;
    if(XmIsTextField(w)) {
        if(!b->styleBound) {
            XtAddCallback(w,XmNmodifyVerifyCallback,overwrite251,(XtPointer)b);
            XtAddEventHandler(w,ExposureMask|FocusChangeMask,False,hint251,(XtPointer)b);
            b->styleBound=1;
        }
        if(XtIsRealized(w) && !XmTextFieldGetLastPosition(w))
            XClearArea(display,XtWindow(w),0,0,0,0,True);
    }
    if(s->wrap && XmIsLabel(w)) {
        int i;
        for(i=0;i<b->form->count;i++) if(b->form->widgets[i]==w) {
            wrap_label251(w,b->form->items[i].text,b->state->width);
            break;
        }
    }
    if(s->roleSet || s->inkSet) {
        Pixel fg=b->originalFg,bg=b->originalBg;
        if(s->role==2) {bg=b->originalFg;fg=b->originalBg;}
        if(s->role==1 || s->role==3) {
            Pixel emphasis;
            XtVaGetValues(w,s->role==1?XmNbottomShadowColor:XmNhighlightColor,&emphasis,NULL);
            if(emphasis!=bg) fg=emphasis;
        }
        if(s->inkSet && s->ink>=0) fg=desktop_ink251(w,fg,bg,s->ink);
        XtVaSetValues(w,XmNforeground,fg,XmNbackground,bg,NULL);
    }
    return 1;
}
