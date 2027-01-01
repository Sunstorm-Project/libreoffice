#include "native-combo-extra251.inc"
/* Motif 1.2 on Solaris 2.5.1 lacks XmComboBox and XmNotebook. */
/* XmOptionMenu always copies a selected label and negotiates space
   for its longest item. Editable selectors have one value, held by
   XmTextField. Post their native menu from an arrow instead. */
static void post_choices251(Widget arrow,XtPointer data,XtPointer call) {
    Widget pane=NULL,host=XtParent(arrow);
    Position x,y;
    Dimension height;
    XButtonPressedEvent event={0};
    if(!XtIsSensitive(arrow) || !XtIsRealized(host)) return;
    XtVaGetValues(arrow,XmNuserData,&pane,NULL);
    if(!pane || XtIsManaged(pane)) return;
    XtVaGetValues(host,XmNheight,&height,NULL);
    XtTranslateCoords(host,0,(Position)height,&x,&y);
    event.type=ButtonPress;event.button=Button3;event.display=display;
    event.window=XtWindow(host);event.root=RootWindowOfScreen(XtScreen(host));
    event.x_root=x;event.y_root=y;event.time=XtLastTimestampProcessed(display);
    XmMenuPosition(pane,&event);
    XtManageChild(pane);
}
static void choice_key251(Widget field,XtPointer ptr,XEvent *ev,Boolean *dispatch) {
    KeySym key;
    unsigned int modifiers;
    if(ev->type!=KeyPress) return;
    key=XLookupKeysym(&ev->xkey,0);
    modifiers=ev->xkey.state&(ShiftMask|ControlMask|Mod1Mask);
    if((key==XK_F4 && !modifiers) ||
       (key==XK_Down && modifiers==Mod1Mask)) {
        if(!XtIsSensitive((Widget)ptr)) return;
        *dispatch=False;
        post_choices251((Widget)ptr,NULL,NULL);
    }
}
static void combo_rows251(Widget combo,struct item251 *a,struct binding251 *binding) {
    const struct combo251 *state=(const struct combo251 *)a->text;
    const char *text=state->rows;
    int j;
    Cardinal count=0;
    Widget menu=NULL,selected=NULL;
    WidgetList children=NULL;
    if(XmIsTextField(combo)) XtVaGetValues(combo,XmNuserData,&combo,NULL);
    if(state->entry) XtVaGetValues(combo,XmNuserData,&menu,NULL);
    else XtVaGetValues(combo,XmNsubMenuId,&menu,NULL);
    XtVaSetValues(menu,XmNpacking,XmPACK_COLUMN,XmNnumColumns,
        state->maxRows>0 && a->length>0?1+(a->length-1)/state->maxRows:1,NULL);
    XtVaGetValues(menu,XmNchildren,&children,XmNnumChildren,&count,NULL);
    /* Reuse the existing prefix. If the sequence changes class, retire
       the tail before appending new gadgets. Xt may defer destruction. */
    {
        int reuse=0,custom=state->render!=NULL || state->icons!=NULL;
        /* A decorated list shares a single short-lived X paint cache.
           The individual buttons still own their final pixmaps. */
        struct icon_batch251 batch;
        if(custom) init_icons251(&batch);
        for(j=0;j<(int)count;j++) {
            Widget child=children[j];
            /* A second rebuild can run before Xt removes the destroyed
               suffix. Only managed children belong to the live menu. */
            if(!XtIsManaged(child) || j>=a->length ||
               (state->indices[j]<0 ? !XmIsSeparatorGadget(child) :
                 custom ? !XmIsPushButton(child) : !XmIsPushButtonGadget(child))) break;
            ++reuse;
        }
        for(j=count;j>reuse;--j) {
            if(!XtIsManaged(children[j-1])) continue;
            XtUnmanageChild(children[j-1]);
            XtDestroyWidget(children[j-1]);
        }
        /* Re-read after removal. Xt may defer destruction during
           dispatch. Never manage the retired, now hidden tail again. */
        XtVaGetValues(menu,XmNchildren,&children,XmNnumChildren,&count,NULL);
        for(j=0;j<a->length;j++) {
            Widget button;
            int index=state->indices[j];
            if(index<0) {
                if(j>=reuse) XtVaCreateWidget("separator",xmSeparatorGadgetClass,menu,NULL);
                text+=strlen(text)+1;
                continue;
            }
            if(j<reuse) button=children[j];
            else {
                button=XtVaCreateWidget("choice",custom?xmPushButtonWidgetClass:xmPushButtonGadgetClass,menu,NULL);
                XtAddCallback(button,XmNactivateCallback,combo_pick251,(XtPointer)binding);
            }
            {
                XmString item=XmStringCreateLtoR((char *)text,XmFONTLIST_DEFAULT_TAG);
                XtVaSetValues(button,XmNlabelString,item,XmNuserData,index+1,
                    XmNmarginBottom,(state->recent && j==state->recent-1)?6:2,NULL);
                XmStringFree(item);
            }
            if(custom) {
                combo_image251(button,state,index,index==a->checked,text,binding,&batch);
                if(binding->form->result==-1) break;
            }
            if(index==a->checked && j>=state->recent) selected=button;
            text+=strlen(text)+1;
        }
        if(custom) end_paint251(&batch.paint);
        if(binding->form->result==-1) return;
        if(a->length>reuse) {
            Cardinal total=0;
            /* Creation can relocate the children array. Negotiate layout
               once with final captions and pixmaps for the entire suffix. */
            XtVaGetValues(menu,XmNchildren,&children,XmNnumChildren,&total,NULL);
            if(total<count || total-count!=(Cardinal)(a->length-reuse)) {
                binding->form->result=-1;
                return;
            }
            XtManageChildren(children+count,total-count);
        }
    }
    if(!state->entry) {
        if(selected) XtVaSetValues(combo,XmNmenuHistory,selected,NULL);
        else label251(XmOptionButtonGadget(combo)," ");
    }
    /* The edit host owns sensitivity. On re-enable the arrow must
       reflect row availability even if no list rebuild was requested. */
    XtSetSensitive(combo,(state->entry || a->enabled) && a->length>0);
}
static Widget create_combo251(Widget parent,struct item251 *a,struct binding251 *binding) {
    Arg args[1];
    const struct combo251 *state=(const struct combo251 *)a->text;
    Widget menu,combo,entry=NULL;
    if(state->entry) {
        parent=XtVaCreateManagedWidget("editableCombo",xmFormWidgetClass,parent,NULL);
        XtSetArg(args[0],XmNpopupEnabled,False);
        menu=XmCreatePopupMenu(parent,"choices",args,1);
        combo=XtVaCreateManagedWidget("choicesArrow",xmArrowButtonGadgetClass,parent,
            XmNuserData,menu,XmNarrowDirection,XmARROW_DOWN,XmNwidth,21,
            XmNrightAttachment,XmATTACH_FORM,XmNtopAttachment,XmATTACH_FORM,
            XmNbottomAttachment,XmATTACH_FORM,NULL);
        XtAddCallback(combo,XmNactivateCallback,post_choices251,NULL);
        entry=XtVaCreateManagedWidget("entry",xmTextFieldWidgetClass,parent,
            XmNvalue,state->entry,XmNcolumns,20,XmNuserData,combo,
            XmNleftAttachment,XmATTACH_FORM,XmNtopAttachment,XmATTACH_FORM,
            XmNrightAttachment,XmATTACH_WIDGET,XmNrightWidget,combo,NULL);
        XtInsertEventHandler(entry,KeyPressMask,False,choice_key251,(XtPointer)combo,XtListHead);
        XtSetSensitive(parent,a->enabled);
        XtSetSensitive(entry,a->enabled);
        XtAddCallback(entry,XmNvalueChangedCallback,form_change251,(XtPointer)binding);
    } else {
        menu=XmCreatePulldownMenu(parent,"choices",NULL,0);
        XtSetArg(args[0],XmNsubMenuId,menu);
        combo=XmCreateOptionMenu(parent,"selection",args,1);
        XtUnmanageChild(XmOptionLabelGadget(combo));
    }
    XtAddCallback(menu,XmNmapCallback,combo_popup251,(XtPointer)binding);
    XtAddCallback(menu,XmNunmapCallback,combo_popup251,(XtPointer)binding);
    combo_rows251(combo,a,binding);
    if(entry) return entry;
    XtManageChild(combo);
    return combo;
}
/* Route the same page request as a native tab click. The controller
   may veto it, replace the whole notebook, or close the dialog. */
static int book_step251(struct form251 *f,int book,int step,int focusTab) {
    int current,count,best,i,chosen=-1;
    Widget target=NULL;
    if(!attached_form251(f) || f->updating || f->result!=-2 ||
       !f->layout || book<0 || book>=f->count || f->items[book].kind!=BOOK251 ||
       f->layout[book].hidden) return 0;
    current=f->layout[book].value;
    count=f->layout[book].count;
    if(current<0 || current>=count || count<2) return 0;
    best=count;
    for(i=book+1;i<f->count;++i) {
        Widget tab=NULL;
        int distance;
        if(f->items[i].kind!=PAGE251 || f->layout[i].parent!=book ||
           !f->items[i].enabled) continue;
        distance=(f->layout[i].value-current)*step;
        if(distance<0) distance+=count;
        if(!distance || distance>=best) continue;
        XtVaGetValues(f->widgets[i],XmNuserData,&tab,NULL);
        if(!tab || !XtIsManaged(tab) || !XtIsSensitive(tab)) continue;
        best=distance;
        target=tab;
        chosen=f->layout[i].value;
    }
    if(!target) return 0;
    form_change251(target,(XtPointer)&f->bindings[book],NULL);
    if(focusTab && attached_form251(f) && f->result==-2 &&
       f->layout[book].value==chosen)
        XmProcessTraversal(target,XmTRAVERSE_CURRENT);
    return 1;
}
static int book_direction251(KeySym key,unsigned state,int tab) {
    unsigned mods=state&(ShiftMask|ControlMask|Mod1Mask|Mod4Mask);
    if(tab && !mods) return key==XK_Left?-1:key==XK_Right?1:0;
    if(mods==ControlMask && key==XK_Next) return 1;
    if((mods&~ShiftMask)!=ControlMask) return 0;
    if(key==XK_Prior) return -1;
    if(key==XK_Tab) return mods&ShiftMask?-1:1;
    return 0;
}
static void tab_key251(Widget tab,XtPointer data,XEvent *event,Boolean *dispatch) {
    struct binding251 *b=(struct binding251 *)data;
    int step;
    if(!*dispatch || event->type!=KeyPress) return;
    step=book_direction251(XLookupKeysym(&event->xkey,0),event->xkey.state,1);
    if(step && book_step251(b->form,b->index,step,1)) *dispatch=False;
}
static void show_page251(struct form251 *f,int index) {
    Widget incoming=NULL;
    int i;
    for(i=index+1;i<f->count;i++) {
        Widget tab=NULL;
        int selected;
        if(f->items[i].kind!=PAGE251 || f->layout[i].parent!=index) continue;
        selected=f->layout[i].value==f->layout[index].value;
        if(selected!=!!XtIsManaged(f->widgets[i])) {
            if(selected) incoming=f->widgets[i];
            else XtUnmanageChild(f->widgets[i]);
        }
        XtVaGetValues(f->widgets[i],XmNuserData,&tab,NULL);
        if(tab) {
            /* XtIsSensitive also includes ancestors. Keep local sensitivity
               correct even while the whole notebook is disabled. */
            XtSetSensitive(tab,f->items[i].enabled?True:False);
            if(!!XmToggleButtonGetState(tab)!=selected)
                XmToggleButtonSetState(tab,selected,False);
        }
    }
    /* Backward navigation must also detach the outgoing page before
       RowColumn measures the incoming one. */
    if(incoming) XtManageChild(incoming);
}
