#include "native-combo-extra251.inc"
/* Motif 1.2 on Solaris 2.5.1 lacks XmComboBox and XmNotebook. */
static void combo_rows251(Widget combo,struct item251 *a,struct binding251 *binding) {
    const struct combo251 *state=(const struct combo251 *)a->text;
    const char *text=state->rows;
    int j;
    Cardinal count=0;
    Widget menu=NULL,selected=NULL;
    WidgetList children=NULL;
    if(XmIsTextField(combo)) XtVaGetValues(combo,XmNuserData,&combo,NULL);
    XtVaGetValues(combo,XmNsubMenuId,&menu,NULL);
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
            if(j>=a->length ||
               (state->indices[j]<0 ? !XmIsSeparatorGadget(child) :
                 custom ? !XmIsPushButton(child) : !XmIsPushButtonGadget(child))) break;
            ++reuse;
        }
        for(j=count;j>reuse;--j) {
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
    if(state->entry) label251(XmOptionButtonGadget(combo)," ");
    else if(selected) XtVaSetValues(combo,XmNmenuHistory,selected,NULL);
    else label251(XmOptionButtonGadget(combo)," ");
    XtSetSensitive(combo,a->enabled && a->length>0);
}
static Widget create_combo251(Widget parent,struct item251 *a,struct binding251 *binding) {
    Arg args[1];
    const struct combo251 *state=(const struct combo251 *)a->text;
    Widget menu,combo,entry=NULL;
    if(state->entry) {
        parent=XtVaCreateManagedWidget("editableCombo",xmRowColumnWidgetClass,parent,
            XmNorientation,XmHORIZONTAL,XmNspacing,0,NULL);
        entry=XtVaCreateManagedWidget("entry",xmTextFieldWidgetClass,parent,
            XmNvalue,state->entry,XmNcolumns,20,NULL);
        XtSetSensitive(entry,a->enabled);
        XtAddCallback(entry,XmNvalueChangedCallback,form_change251,(XtPointer)binding);
    }
    menu=XmCreatePulldownMenu(parent,"choices",NULL,0);
    XtAddCallback(menu,XmNmapCallback,combo_popup251,(XtPointer)binding);
    XtAddCallback(menu,XmNunmapCallback,combo_popup251,(XtPointer)binding);
    XtSetArg(args[0],XmNsubMenuId,menu);
    combo=XmCreateOptionMenu(parent,"selection",args,1);
    XtUnmanageChild(XmOptionLabelGadget(combo));
    combo_rows251(combo,a,binding);
    XtManageChild(combo);
    if(entry) {XtVaSetValues(entry,XmNuserData,combo,NULL);return entry;}
    return combo;
}
static void show_page251(struct form251 *f,int index) {
    int i;
    for(i=index+1;i<f->count;i++) {
        Widget tab=NULL;
        int selected;
        if(f->items[i].kind!=PAGE251 || f->layout[i].parent!=index) continue;
        selected=f->layout[i].value==f->layout[index].value;
        if(selected!=!!XtIsManaged(f->widgets[i])) {
            if(selected) XtManageChild(f->widgets[i]); else XtUnmanageChild(f->widgets[i]);
        }
        XtVaGetValues(f->widgets[i],XmNuserData,&tab,NULL);
        if(tab) {
            if(!!XtIsSensitive(tab)!=!!f->items[i].enabled)
                XtSetSensitive(tab,f->items[i].enabled);
            if(!!XmToggleButtonGetState(tab)!=selected)
                XmToggleButtonSetState(tab,selected,False);
        }
    }
}
