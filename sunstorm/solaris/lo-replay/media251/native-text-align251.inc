/* Motif 1.2 has symmetric text margins. Keep geometry separate from the
   value so selection offsets, paste and verification refer to real text. */
static Widget edit_host251(Widget parent) {
    return XtVaCreateManagedWidget("fieldArea",xmFormWidgetClass,parent,
        XmNresizePolicy,XmRESIZE_NONE,XmNmarginWidth,0,XmNmarginHeight,0,NULL);
}
static Widget field_box251(Widget w) {
    return XmIsText(w)?XtParent(w):w;
}
static Widget edit_parent251(Widget w) {
    Widget parent=XtParent(field_box251(w));
    return parent && XmIsForm(parent) && !strcmp(XtName(parent),"fieldArea")?parent:NULL;
}
static void place_field251(Widget w) {
    Widget box=field_box251(w),host=edit_parent251(w);
    Dimension width,height;
    if(!host) return;
    XtVaGetValues(box,XmNwidth,&width,XmNheight,&height,NULL);
    XtVaSetValues(host,XmNwidth,width,XmNheight,height,NULL);
    XtVaSetValues(box,XmNtopAttachment,XmATTACH_FORM,XmNbottomAttachment,XmATTACH_FORM,
        XmNleftAttachment,XmATTACH_FORM,XmNrightAttachment,XmATTACH_FORM,NULL);
}
static int align_field251(struct widget_binding251 *b) {
    Widget w=b->w,host,box;
    XmFontList font=NULL;
    Dimension margin,shadow,highlight,width,inner;
    int left=0,right=0,extra,oldLeft,oldRight;
    char *text;
    struct edit251 *e;
    if(!w || !b->state || !(e=b->state->edit)) return 0;
    host=edit_parent251(w);
    if(!host) return 0;
    box=field_box251(w);
    XtVaGetValues(box,XmNleftOffset,&oldLeft,XmNrightOffset,&oldRight,NULL);
    if(e->align) {
        XtVaGetValues(host,XmNwidth,&width,NULL);
        XtVaGetValues(w,XmNfontList,&font,XmNmarginWidth,&margin,XmNshadowThickness,&shadow,
                      XmNhighlightThickness,&highlight,XmNwidth,&inner,NULL);
        if(!font) return 0;
        text=XmIsText(w)?XmTextGetString(w):XmTextFieldGetString(w);
        if(!text) return 0;
        extra=width-2*(margin+shadow+highlight)-4-cell_width251(font,text);
        if(box!=w) {
            Dimension outer;
            XtVaGetValues(box,XmNwidth,&outer,NULL);
            if(outer>inner) extra-=outer-inner;
        }
        XtFree(text);
        if(extra>0) {
            left=e->align==2?extra:extra/2;
            right=e->align==2?0:extra-left;
        }
    }
    if(oldLeft!=left || oldRight!=right)
        XtVaSetValues(box,XmNleftOffset,left,XmNrightOffset,right,NULL);
    return 1;
}
static void align_resize251(Widget host,XtPointer data,XEvent *ev,Boolean *dispatch) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    if(ev->type==ConfigureNotify && b->state && b->state->edit && b->state->edit->align)
        align_field251(b);
}
static void align_changed251(Widget w,XtPointer data,XtPointer call) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    if(b->state && b->state->edit && b->state->edit->align) align_field251(b);
}
