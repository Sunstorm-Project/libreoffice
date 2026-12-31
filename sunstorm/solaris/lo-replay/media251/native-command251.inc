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
/* Limit palette, strip and GC reuse to a single synchronous pane operation.
   Nothing survives the return to Xt or a later CDE palette change. */
struct icon_batch251 {
    struct paint_cache251 paint;
    Screen *screen;
    Colormap map;
};
static void init_icons251(struct icon_batch251 *batch) {
    batch->screen=NULL;
    begin_paint251(&batch->paint);
}
static int batch_icon251(Widget,struct command251 *,struct icon_batch251 *);
static int command_icon251(Widget,struct command251 *);
static Widget build_commands251(Widget pane,struct command251 *rows,int count,
                                XtCallbackProc callback,XtPointer data) {
    int i;
    struct icon_batch251 batch;
    init_icons251(&batch);
    for(i=0;i<count;i++) {
        struct command251 *row=&rows[i];
        Widget w;

        if(row->kind==4) {
            w=XtVaCreateWidget("toolHost",xmRowColumnWidgetClass,pane,
                XmNuserData,row->base+i+1,XmNmarginWidth,0,XmNmarginHeight,0,XmNspacing,0,NULL);
            XtSetSensitive(w,row->enabled);
            if(row->visible) XtManageChild(w);
            continue;
        }
        if(row->kind==1) {
            w=XtVaCreateWidget("separator",xmSeparatorGadgetClass,pane,XmNuserData,row->base+i+1,NULL);
            if(row->visible) XtManageChild(w);
            continue;
        }
        if(row->child_count) {
            Widget sub=XmCreatePulldownMenu(pane,"sub",NULL,0);
            if(!sub || !build_commands251(sub,row->children,row->child_count,callback,data)) {
                end_paint251(&batch.paint);
                return NULL;
            }
            w=XtVaCreateWidget("cascade",xmCascadeButtonWidgetClass,pane,XmNsubMenuId,sub,NULL);
        } else if(row->kind>=2)
            w=XtVaCreateWidget("toggle",xmToggleButtonWidgetClass,pane,
                XmNset,row->active,XmNindicatorType,row->kind==3?XmONE_OF_MANY:XmN_OF_MANY,NULL);
        else w=XtVaCreateWidget("command",xmPushButtonWidgetClass,pane,NULL);
        label251(w,row->text);
        if(row->visible && row->icon && !batch_icon251(w,row,&batch)) {
            end_paint251(&batch.paint);
            return NULL;
        }
        if(row->visible) XtManageChild(w);
        XtSetSensitive(w,row->enabled);
        XtVaSetValues(w,XmNuserData,row->base+i+1,NULL);
        if(row->child_count) continue;
        if(row->accelerator) {
            XmString caption=XmStringCreateLocalized((char*)row->shortcut);
            XtVaSetValues(w,XmNaccelerator,row->accelerator,XmNacceleratorText,caption,NULL);
            XmStringFree(caption);
        }
        XtAddCallback(w,row->kind>=2?XmNvalueChangedCallback:XmNactivateCallback,callback,data);
    }
    end_paint251(&batch.paint);
    return pane;
}
/* Hosted controls follow their ordinal among hosts, even when Weld
   inserts ordinary commands before construction or changes their IDs. */
static Widget tool_host251(Widget pane,int ordinal) {
    WidgetList children=NULL;
    Cardinal count=0,k;
    XtVaGetValues(pane,XmNchildren,&children,XmNnumChildren,&count,NULL);
    for(k=0;k<count;k++)
        if(XmIsRowColumn(children[k]) && --ordinal==0) return children[k];
    return NULL;
}
static int refresh_commands251(Widget pane,struct command251 *commands,int length) {
    struct icon_batch251 batch;
    init_icons251(&batch);
    WidgetList children=NULL;
    Cardinal count=0,k;
    XtVaGetValues(pane,XmNchildren,&children,XmNnumChildren,&count,NULL);
    if(count!=(Cardinal)length) {
        end_paint251(&batch.paint);return 0;
    }
    for(k=0;k<count;k++) {
        int index=0;
        struct command251 *row;
        XtVaGetValues(children[k],XmNuserData,&index,NULL);
        index-=commands[0].base;
        if(index<=0 || index>length) {end_paint251(&batch.paint);return 0;}
        row=&commands[index-1];
        /* A stale command must never write toggle resources onto a
           separator gadget, push button, cascade or hosted control. */
        if((row->kind==4)!=!!XmIsRowColumn(children[k]) ||
           (row->kind==1)!=!!XmIsSeparatorGadget(children[k]) ||
           (!row->child_count && (row->kind==2 || row->kind==3))!=!!XmIsToggleButton(children[k]) ||
           (!row->child_count && row->kind==0)!=!!XmIsPushButton(children[k])) {
            end_paint251(&batch.paint);return 0;
        }
        if(row->child_count || XmIsCascadeButton(children[k])) {
            Widget sub=NULL;
            if(!row->child_count || !XmIsCascadeButton(children[k])) {
                end_paint251(&batch.paint);return 0;
            }
            XtVaGetValues(children[k],XmNsubMenuId,&sub,NULL);
            if(!sub || !refresh_commands251(sub,row->children,row->child_count)) {
                end_paint251(&batch.paint);return 0;
            }
        }
        XtSetSensitive(children[k],row->enabled);
        if(row->kind==4) {
            if(row->visible) XtManageChild(children[k]);else XtUnmanageChild(children[k]);
            continue;
        }
        if(!row->child_count && row->kind>=2) XmToggleButtonSetState(children[k],row->active,False);
        if(row->kind!=1) {
            if(row->visible && row->redraw && row->icon) label251(children[k],row->text);
            if(row->visible && row->redraw && !batch_icon251(children[k],row,&batch)) {
                end_paint251(&batch.paint);return 0;
            }
            if(!row->icon) label251(children[k],row->text);
        }
        if(row->visible) XtManageChild(children[k]);else XtUnmanageChild(children[k]);
    }
    end_paint251(&batch.paint);
    return 1;
}
int sst251_popup_v6(unsigned long window,int x,int y,struct command251 *rows,int count,int *cancel) {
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
