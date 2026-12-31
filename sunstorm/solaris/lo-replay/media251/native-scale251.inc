/* SPDX-License-Identifier: MPL-2.0 */
/* XmScale's scaleMultiple sets the page size, not the unit increment.
   Keep the full range for pointer tracking. The angle controls use
   increments of 15 but their maximum is 359, not a multiple of 15. */
static int scale_step251(const struct range251 *r,int value,int direction) {
    if(r->reverse) direction=-direction;
    /* validRange bounds the span to INT_MAX. Compare distances before
       adding the step so that even the last partial step is safe. */
    if(direction>0) return r->upper-value<=r->step?r->upper:value+r->step;
    return value-r->lower<=r->step?r->lower:value-r->step;
}
static void scale_input251(Widget w,XtPointer data,XEvent *e,Boolean *dispatch) {
    struct binding251 *binding=(struct binding251*)data;
    struct form251 *f=binding->form;
    const struct range251 *r;
    Widget scale;
    int direction,value,next;
    if(!*dispatch || !attached_form251(f) || f->result!=-2 || f->updating) return;
    scale=f->widgets[binding->index];
    if(!XtIsSensitive(scale)) return;
    r=(const struct range251*)f->items[binding->index].text;
    if(e->type==KeyPress) {
        KeySym sym;
        if(r->step==1 || (e->xkey.state&(ShiftMask|ControlMask|Mod1Mask))) return;
        sym=XLookupKeysym(&e->xkey,0);
        if(!r->vertical && (sym==XK_Left || sym==XK_Right))
            direction=sym==XK_Right?1:-1;
        else if(r->vertical && (sym==XK_Up || sym==XK_Down))
            direction=sym==XK_Down?1:-1;
        else return;
    } else if(e->type==ButtonPress &&
              (e->xbutton.button==Button4 || e->xbutton.button==Button5)) {
        direction=e->xbutton.button==Button4?1:-1;
        if(r->vertical) direction=-direction;
    } else return;
    *dispatch=False;
    XmScaleGetValue(scale,&value);
    next=scale_step251(r,value,direction);
    if(next==value) return;
    XmScaleSetValue(scale,next);
    form_change251(scale,data,NULL);
}
static void bind_scale251(Widget scale,struct binding251 *binding) {
    WidgetList children=NULL;
    Cardinal count=0,i;
    XtInsertEventHandler(scale,KeyPressMask|ButtonPressMask,False,scale_input251,
                         (XtPointer)binding,XtListHead);
    /* Motif can direct traversal and mouse events to the internal bar. */
    XtVaGetValues(scale,XmNchildren,&children,XmNnumChildren,&count,NULL);
    for(i=0;i<count;i++) if(XmIsScrollBar(children[i]))
        XtInsertEventHandler(children[i],KeyPressMask|ButtonPressMask,False,
                             scale_input251,(XtPointer)binding,XtListHead);
}
