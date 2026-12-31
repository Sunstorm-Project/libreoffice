static Widget find_bar251(Widget w,int axis) {
    Widget bar=NULL;
    if(XmIsScrollBar(w)) return w;
    while(w && !XmIsScrolledWindow(w)) w=XtParent(w);
    if(w) XtVaGetValues(w,axis?XmNverticalScrollBar:XmNhorizontalScrollBar,&bar,NULL);
    return bar;
}
static int adjust251(Widget w,struct adjustment251 *a,int axis,int write,struct managed_view251 *view) {
    Widget bar=view?view->bar[axis]:find_bar251(w,axis);
    int lower,upper,val,page,step,jump,old=0;
    Dimension thick=0;
    if(!bar || !a) return 0;
    if(write && (a->mask&64)) {
        Widget host=XtParent(bar);
        Pixel bg,top,bottom,fg;
        XtVaGetValues(host,XmNbackground,&bg,XmNforeground,&fg,
            XmNtopShadowColor,&top,XmNbottomShadowColor,&bottom,NULL);
        XtVaSetValues(bar,XmNbackground,bg,XmNforeground,fg,
            XmNtopShadowColor,top,XmNbottomShadowColor,bottom,NULL);
        a->mask&=~64;
        if(!a->mask) return 1;
    }
    XtVaGetValues(bar,XmNminimum,&lower,XmNmaximum,&upper,
                  axis?XmNwidth:XmNheight,&thick,NULL);
    XmScrollBarGetValues(bar,&val,&page,&step,&jump);
    if(write) {
        old=val;
        if(a->mask&2) upper=a->upper>lower?a->upper:lower+1;
        if(a->mask&4) page=a->page;
        if(a->mask&8) step=a->step;
        if(a->mask&16) jump=a->jump;
        if(a->mask&1) val=a->value;
        if(page<1) page=1;
        if(page>upper-lower) page=upper-lower;
        if(val<lower) val=lower;
        if(val>upper-page) val=upper-page;
        if(step<1) step=1;
        if(jump<1) jump=1;
        if((a->mask&32) && a->thickness>0) {
            thick=a->thickness;
            XtVaSetValues(bar,axis?XmNwidth:XmNheight,thick,NULL);
        }
        if(a->mask&2) XtVaSetValues(bar,XmNmaximum,upper,XmNsliderSize,page,XmNvalue,val,NULL);
        a->mask=0;

    }
    a->value=val;a->upper=upper;a->page=page;a->step=step;a->jump=jump;a->thickness=thick;
    /* Notify last. A value-change handler may close the entire dialog. */
    if(view && write) {
        view->last[axis]=val;
        XmScrollBarSetValues(bar,val,page,step,jump,False);
        manage_axis251(view,axis);
    } else if(write) XmScrollBarSetValues(bar,val,page,step,jump,old!=val);
    return 1;
}
