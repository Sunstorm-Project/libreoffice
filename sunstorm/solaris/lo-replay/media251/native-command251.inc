struct choice_menu251 { int selected,closed; };
static void release_menu251(Widget w,XtPointer data,XtPointer unused) {
    XtFree(data);
}
static void menu_pick251(Widget w,XtPointer data,XtPointer event) {
    struct choice_menu251 *state=(struct choice_menu251 *)data;
    XtVaGetValues(w,XmNuserData,&state->selected,NULL);
    state->closed=1;
}
static void menu_close251(Widget w,XtPointer data,XtPointer event) {
    ((struct choice_menu251 *)data)->closed=1;
}
static int command_icon251(Widget,struct command251 *);
static Widget build_commands251(Widget pane,struct command251 *rows,int count,
                                XtCallbackProc callback,XtPointer data) {
    int i;
    for(i=0;i<count;i++) {
        struct command251 *row=&rows[i];
        Widget w;

        if(row->kind==1) {
            w=XtVaCreateWidget("separator",xmSeparatorGadgetClass,pane,XmNuserData,i+1,NULL);
            if(row->visible) XtManageChild(w);
            continue;
        }
        if(row->kind>=2)
            w=XtVaCreateWidget("toggle",xmToggleButtonWidgetClass,pane,
                XmNset,row->active,XmNindicatorType,row->kind==3?XmONE_OF_MANY:XmN_OF_MANY,NULL);
        else w=XtVaCreateWidget("command",xmPushButtonWidgetClass,pane,NULL);
        label251(w,row->text);
        if(row->visible && row->icon && !command_icon251(w,row)) return NULL;
        if(row->visible) XtManageChild(w);
        XtSetSensitive(w,row->enabled);
        XtVaSetValues(w,XmNuserData,i+1,NULL);
        XtAddCallback(w,row->kind>=2?XmNvalueChangedCallback:XmNactivateCallback,callback,data);
    }
    return pane;
}
int sst251_popup_v3(unsigned long window,int x,int y,struct command251 *rows,int count,int *cancel) {
    struct choice_menu251 *state;
    int result;
    Widget shell,anchor,pane;
    XButtonEvent event;
    Window child,root;
    int xx,yy;
    unsigned int mask;
    if(!display || !ctx || count<1) return -1;
    memset(&event,0,sizeof(event));
    root=DefaultRootWindow(display);
    if(window && x>=0 && y>=0) {
        if(!XTranslateCoordinates(display,window,root,x,y,&xx,&yy,&child)) return -1;
    } else if(!XQueryPointer(display,root,&root,&child,&xx,&yy,&x,&y,&mask)) return -1;
    shell=XtVaAppCreateShell("popup","Office",overrideShellWidgetClass,display,
        XtNmappedWhenManaged,False,XtNwidth,1,XtNheight,1,NULL);
    state=(struct choice_menu251 *)XtCalloc(1,sizeof(*state));
    XtAddCallback(shell,XmNdestroyCallback,release_menu251,(XtPointer)state);
    anchor=XtVaCreateManagedWidget("anchor",xmRowColumnWidgetClass,shell,NULL);
    XtRealizeWidget(shell);
    pane=XmCreatePopupMenu(anchor,"menu",NULL,0);
    if(!build_commands251(pane,rows,count,menu_pick251,(XtPointer)state)) {
        XtDestroyWidget(shell);return -1;
    }
    XtAddCallback(pane,XmNunmapCallback,menu_close251,(XtPointer)state);
    event.type=ButtonPress;event.button=Button3;event.display=display;
    event.window=XtWindow(anchor);event.root=root;event.x_root=xx;event.y_root=yy;
    event.time=XtLastTimestampProcessed(display);
    XmMenuPosition(pane,&event);
    XtManageChild(pane);
    while(!*cancel && !state->closed && XtIsManaged(pane)) XtAppProcessEvent(ctx,XtIMAll);
    XtRemoveCallback(pane,XmNunmapCallback,menu_close251,(XtPointer)state);
    result=state->selected-1;
    XtDestroyWidget(shell);
    return result;
}
