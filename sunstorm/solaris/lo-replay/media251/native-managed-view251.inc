/* SPDX-License-Identifier: MPL-2.0 */
/* Weld user-managed scrolling keeps the work window stationary. The
   controller interprets the scrollbar units and repaints visible data. */
struct managed_view251 {
    Widget outer,work,bar[2];
    struct binding251 *binding;
    int policies,shown[2],last[2];
};
static void sync_change251(struct form251 *,int,int);
static void release_view251(Widget w,XtPointer ptr,XtPointer unused) {
    XtFree((char*)ptr);
}
static void manage_axis251(struct managed_view251 *view,int axis) {
    Widget bar=view->bar[axis];
    int policy=(view->policies>>(2*axis))&3;
    int maximum,page,show;
    XtVaGetValues(bar,XmNmaximum,&maximum,XmNsliderSize,&page,NULL);
    show=policy==AXIS_SHOW251 || (policy==AXIS_AUTO251 && maximum>page);
    if(view->shown[axis]==show) return;
    view->shown[axis]=show;
    if(show) XtManageChild(bar);
    if(axis) {
        XtVaSetValues(view->work,XmNrightAttachment,show?XmATTACH_WIDGET:XmATTACH_FORM,
            XmNrightWidget,show?bar:NULL,NULL);
        XtVaSetValues(view->bar[0],XmNrightAttachment,show?XmATTACH_WIDGET:XmATTACH_FORM,
            XmNrightWidget,show?bar:NULL,NULL);
    } else {
        XtVaSetValues(view->work,XmNbottomAttachment,show?XmATTACH_WIDGET:XmATTACH_FORM,
            XmNbottomWidget,show?bar:NULL,NULL);
    }
    if(!show) XtUnmanageChild(bar);
}
static void view_scrolled251(Widget w,XtPointer ptr,XtPointer call) {
    struct managed_view251 *view=(struct managed_view251*)ptr;
    struct binding251 *binding=view->binding;
    struct form251 *f;
    int axis,value,ok;
    if(!binding || !call || !attached_form251(binding->form)) return;
    f=binding->form;
    if(f->updating || f->result!=-2 || !f->change) return;
    axis=w==view->bar[1];
    value=((XmScrollBarCallbackStruct*)call)->value;
    if(view->last[axis]==value) return;
    view->last[axis]=value;
    if(!f->layout || !f->layout[binding->index].ops ||
       !(f->layout[binding->index].ops->inputFlags&SCROLLSIGNAL251)) return;
    ok=f->change(f->model,binding->index,
        f->items[binding->index].kind==MULTILINE251?NULL:(axis?"V":"H"),value);
    sync_change251(f,1,ok);
}
static void view_wheel251(Widget w,XtPointer ptr,XEvent *ev,Boolean *dispatch) {
    struct managed_view251 *view=(struct managed_view251*)ptr;
    Widget bar;
    int axis,val,page,step,jump,upper;
    if(!view->binding || ev->type!=ButtonPress ||
       (ev->xbutton.button!=Button4 && ev->xbutton.button!=Button5) ||
       (ev->xbutton.state&(ControlMask|Mod1Mask))) return;
    axis=(ev->xbutton.state&ShiftMask)?0:1;
    if(!view->shown[axis] || !XtIsSensitive(view->bar[axis])) return;
    bar=view->bar[axis];
    XmScrollBarGetValues(bar,&val,&page,&step,&jump);
    XtVaGetValues(bar,XmNmaximum,&upper,NULL);
    if(ev->xbutton.button==Button4) val=val<step?0:val-step;
    else val=step>upper-page-val?upper-page:val+step;
    *dispatch=False;
    XmScrollBarSetValues(bar,val,page,step,jump,True);
}
static struct managed_view251 *managed_view251(Widget work) {
    struct managed_view251 *view=NULL;
    XtVaGetValues(XtParent(work),XmNuserData,&view,NULL);
    return view;
}
static Widget make_view251(Widget parent,struct layout251 *l,struct binding251 *b) {
    int axis;
    struct managed_view251 *view=(struct managed_view251*)XtCalloc(1,sizeof(*view));
    view->binding=b;view->policies=l->count;
    view->outer=XtVaCreateManagedWidget("managedView",xmFormWidgetClass,parent,
        XmNuserData,view,XmNwidth,l->width>0?l->width:320,
        XmNheight,l->height>0?l->height:128,XmNresizePolicy,XmRESIZE_NONE,NULL);
    XtAddCallback(view->outer,XmNdestroyCallback,release_view251,(XtPointer)view);
    view->bar[0]=XtVaCreateWidget("horizontal",xmScrollBarWidgetClass,view->outer,
        XmNorientation,XmHORIZONTAL,XmNmaximum,1,XmNsliderSize,1,XmNpageIncrement,1,
        XmNleftAttachment,XmATTACH_FORM,XmNrightAttachment,XmATTACH_FORM,
        XmNbottomAttachment,XmATTACH_FORM,NULL);
    view->bar[1]=XtVaCreateWidget("vertical",xmScrollBarWidgetClass,view->outer,
        XmNorientation,XmVERTICAL,XmNmaximum,1,XmNsliderSize,1,XmNpageIncrement,1,
        XmNrightAttachment,XmATTACH_FORM,XmNtopAttachment,XmATTACH_FORM,
        XmNbottomAttachment,XmATTACH_FORM,NULL);
    if(l->value==VIEW_MANAGED_CANVAS251)
        view->work=XtVaCreateWidget("work",xmFormWidgetClass,view->outer,
            XmNresizePolicy,XmRESIZE_NONE,NULL);
    else
        view->work=XtVaCreateWidget("work",xmRowColumnWidgetClass,view->outer,
            XmNorientation,XmVERTICAL,XmNresizeWidth,False,XmNresizeHeight,False,NULL);
    XtVaSetValues(view->work,XmNleftAttachment,XmATTACH_FORM,XmNtopAttachment,XmATTACH_FORM,
        XmNrightAttachment,XmATTACH_FORM,XmNbottomAttachment,XmATTACH_FORM,NULL);
    for(axis=0;axis<2;++axis) {
        XtAddCallback(view->bar[axis],XmNvalueChangedCallback,view_scrolled251,(XtPointer)view);
        XtAddCallback(view->bar[axis],XmNdragCallback,view_scrolled251,(XtPointer)view);
        manage_axis251(view,axis);
    }
    XtManageChild(view->work);
    return view->work;
}
