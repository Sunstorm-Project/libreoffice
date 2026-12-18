struct collapsed251 {
    Widget *hidden,edit;
    Cardinal count;
    Dimension width,height,editWidth;
};
static int contains251(Widget parent,Widget child) {
    while(child && child!=parent) child=XtParent(child);
    return child!=NULL;
}
/* Walk only the paths to the requested controls. Hiding a sibling as a
   unit preserves notebook state and the internal layout of complex controls. */
static void collect_hidden251(struct collapsed251 *c,Widget root,Widget other) {
    WidgetList children=NULL;
    Cardinal n=0,i;
    if(root==c->edit || root==other || !XtIsComposite(root)) return;
    XtVaGetValues(root,XtNchildren,&children,XtNnumChildren,&n,NULL);
    for(i=0;i<n;i++) {
        Widget child=children[i];
        if(!XtIsManaged(child)) continue;
        if(contains251(child,c->edit) || contains251(child,other))
            collect_hidden251(c,child,other);
        else {
            c->hidden=(Widget *)XtRealloc((char *)c->hidden,(c->count+1)*sizeof(Widget));
            c->hidden[c->count++]=child;
        }
    }
}
static void free_collapsed251(struct collapsed251 *c) {
    if(c) {XtFree((char *)c->hidden);XtFree((char *)c);}
}
static void constrain251(Widget shell,int locked,Dimension w,Dimension h) {
    XtVaSetValues(shell,XtNminWidth,locked?w:1,XtNminHeight,locked?h:1,
                  XtNmaxWidth,locked?w:WidthOfScreen(XtScreen(shell)),
                  XtNmaxHeight,locked?h:HeightOfScreen(XtScreen(shell)),NULL);
}
static int collapse251(struct form_session251 *s,int restore) {
    struct collapsed251 *c=s->collapsed;
    struct window251 *v=s->window;
    Widget edit,button;
    Cardinal i;
    Dimension w,h;
    if(restore) {
        if(!c) return 1;
        if(!v->resizable) constrain251(s->shell,0,0,0);
        for(i=0;i<c->count;i++) XtManageChild(c->hidden[i]);
        XtVaSetValues(c->edit,XmNwidth,c->editWidth,NULL);
        XtVaSetValues(s->shell,XtNwidth,c->width,XtNheight,c->height,NULL);
        if(!v->resizable) constrain251(s->shell,1,c->width,c->height);
        free_collapsed251(c);s->collapsed=NULL;
        if(v->modal && !s->grabbed) {XtAddGrab(s->shell,True,False);s->grabbed=1;}
        return 1;
    }
    if(c || v->editIndex<0 || v->editIndex>=s->f.count || v->buttonIndex>=s->f.count) return 0;
    edit=s->f.widgets[v->editIndex];
    button=v->buttonIndex<0?NULL:s->f.widgets[v->buttonIndex];
    if(!edit || !contains251(s->board,edit) || (button && !contains251(s->board,button))) return 0;
    c=(struct collapsed251 *)XtCalloc(1,sizeof(*c));
    c->edit=edit;
    XtVaGetValues(s->shell,XtNwidth,&c->width,XtNheight,&c->height,NULL);
    XtVaGetValues(edit,XmNwidth,&c->editWidth,NULL);
    collect_hidden251(c,s->board,button);
    s->collapsed=c;
    if(!v->resizable) constrain251(s->shell,0,0,0);
    if(s->grabbed) {XtRemoveGrab(s->shell);s->grabbed=0;}
    for(i=0;i<c->count;i++) XtUnmanageChild(c->hidden[i]);
    XtVaSetValues(edit,XmNwidth,c->editWidth,NULL);
    XtVaGetValues(s->board,XmNwidth,&w,XmNheight,&h,NULL);
    if(!v->resizable) constrain251(s->shell,1,w,h);
    XmProcessTraversal(edit,XmTRAVERSE_CURRENT);
    return 1;
}
