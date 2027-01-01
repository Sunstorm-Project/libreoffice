#include "native-combo-extra251.inc"
/* Motif 1.2 on Solaris 2.5.1 lacks XmComboBox and XmNotebook. */
/* XmOptionMenu always copies a selected label and negotiates space
   for its longest item. Editable selectors have one value, held by
   XmTextField. Post their native menu from an arrow instead. */
static void editable_rows251(Widget,struct binding251 *);
static void post_choices251(Widget arrow,XtPointer data,XtPointer call) {
    Widget pane=NULL,host=XtParent(arrow);
    struct binding251 *binding=NULL;
    Position x,y;
    Dimension height;
    XButtonPressedEvent event={0};
    if(!XtIsSensitive(arrow) || !XtIsRealized(host)) return;
    XtVaGetValues(arrow,XmNuserData,&pane,NULL);
    if(!pane || XtIsManaged(pane)) return;
    XtVaGetValues(pane,XmNuserData,&binding,NULL);
    if(!binding || !attached_form251(binding->form) || binding->form->result!=-2 ||
       binding->form->updating) return;
    forget_closed251(pane,NULL,NULL);
    editable_rows251(pane,binding);
    if(binding->form->result!=-2) return;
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
static void leaf_choices251(Widget menu,Widget combo,struct item251 *a,struct binding251 *binding) {
    const struct combo251 *state=(const struct combo251 *)a->text;
    const char *text=state->rows;
    int j;
    Cardinal count=0;
    Widget selected=NULL;
    WidgetList children=NULL;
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
}

/* An editable language selector can hold hundreds of decorated rows.
   Motif 1.2 menus have no scrollable viewport. Use bounded cascades,
   creating each range only when the user enters it. Store indices,
   never pointers into the model's replaceable packed text. */
struct choice_range251 {
    struct binding251 *binding;
    int start,length,limit;
};
static void range_choices251(Widget menu,const struct choice_range251 *range);
static void expand_choices251(Widget w,XtPointer data,XtPointer call) {
    struct choice_range251 *range=(struct choice_range251*)data;
    struct form251 *f=range->binding->form;
    Widget sub=NULL;
    Cardinal count=0;
    if(!attached_form251(f) || f->result!=-2 || f->updating || !XtIsManaged(w)) return;
    XtVaGetValues(w,XmNsubMenuId,&sub,NULL);
    if(!sub) {f->result=-1;return;}
    XtVaGetValues(sub,XmNnumChildren,&count,NULL);
    if(!count) range_choices251(sub,range);
}
static int range_size251(int length,int limit) {
    int groups=1+(length-1)/limit;
    if(groups>20) groups=20;
    return 1+(length-1)/groups;
}
/* The Solaris 2.5.1 C headers predate snprintf. A positive SPARC
   int has at most ten digits, followed by two bounded caption parts. */
static void range_caption251(char caption[80],unsigned ordinal,const char *first,const char *last) {
    char digits[10],*out=caption;
    unsigned n=0,i;
    do {
        digits[n++]='0'+ordinal%10;
        ordinal/=10;
    } while(ordinal);
    while(n) *out++=digits[--n];
    *out++='.';*out++=' ';
    for(i=0;i<22 && first[i];++i) *out++=first[i];
    memcpy(out," ... ",5);out+=5;
    for(i=0;i<22 && last[i];++i) *out++=last[i];
    *out=0;
}
static void range_choices251(Widget menu,const struct choice_range251 *range) {
    struct binding251 *b=range->binding;
    struct form251 *f=b->form;
    struct item251 item=f->items[b->index];
    struct combo251 slice=*(const struct combo251*)item.text;
    const char *text=slice.rows;
    int i,end,step;
    if(range->start<0 || range->length<=0 || range->length>item.length-range->start) {
        f->result=-1;return;
    }
    for(i=0;i<range->start;++i) text+=strlen(text)+1;
    if(range->length<=range->limit) {
        slice.indices+=range->start;
        slice.rows=text;
        slice.recent-=range->start;
        if(slice.recent<0) slice.recent=0;
        item.length=range->length;
        item.text=(const char*)&slice;
        leaf_choices251(menu,NULL,&item,b);
        return;
    }
    step=range_size251(range->length,range->limit);
    end=range->start+range->length;
    while(i<end) {
        int first=i,stop=step>end-i?end:i+step;
        const char *left=NULL,*right=NULL;
        char caption[80];
        Widget sub,w;
        XmString label;
        struct choice_range251 *child;
        for(;i<stop;++i) {
            if(slice.indices[i]>=0) {
                if(!left) left=text;
                right=text;
            }
            text+=strlen(text)+1;
        }
        if(!left) continue;
        sub=XmCreatePulldownMenu(menu,"range",NULL,0);
        if(!sub) {f->result=-1;return;}
        /* The ordinal disambiguates equal prefixes and repeated names. */
        range_caption251(caption,first+1,left,right);
        label=XmStringCreateLtoR(caption,XmFONTLIST_DEFAULT_TAG);
        w=XtVaCreateManagedWidget("choicesRange",xmCascadeButtonWidgetClass,menu,
                XmNsubMenuId,sub,XmNlabelString,label,NULL);
        XmStringFree(label);
        child=(struct choice_range251*)XtMalloc(sizeof(*child));
        *child=*range;child->start=first;child->length=stop-first;
        XtAddCallback(w,XmNdestroyCallback,release_menu251,(XtPointer)child);
        XtAddCallback(w,XmNcascadingCallback,expand_choices251,(XtPointer)child);
    }
}
static void editable_rows251(Widget menu,struct binding251 *b) {
    struct item251 *a=b->form->items+b->index;
    const struct combo251 *state=(const struct combo251 *)a->text;
    int limit=HeightOfScreen(XtScreen(menu))/36;
    struct choice_range251 root;
    if(limit<2) limit=2;
    if(limit>24) limit=24;
    if(state->maxRows>0 && state->maxRows<limit) limit=state->maxRows;
    clear_entries251(menu);
    if(!a->length) return;
    root.binding=b;root.start=0;root.length=a->length;root.limit=limit;
    range_choices251(menu,&root);
}
static void combo_rows251(Widget combo,struct item251 *a,struct binding251 *binding) {
    const struct combo251 *state=(const struct combo251 *)a->text;
    Widget menu=NULL;
    if(XmIsTextField(combo)) XtVaGetValues(combo,XmNuserData,&combo,NULL);
    if(state->entry) {
        if(binding->comboPosted) {
            XtVaGetValues(combo,XmNuserData,&menu,NULL);
            editable_rows251(menu,binding);
        }
    } else {
        XtVaGetValues(combo,XmNsubMenuId,&menu,NULL);
        leaf_choices251(menu,combo,a,binding);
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
        XtVaSetValues(menu,XmNuserData,binding,NULL);
        /* Xt unposts before it delivers the row action. Retire the
           children only after dispatch or at the next explicit post. */
        XtAddCallback(menu,XmNunmapCallback,queue_closed251,NULL);
        XtAddCallback(menu,XmNdestroyCallback,forget_closed251,NULL);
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
