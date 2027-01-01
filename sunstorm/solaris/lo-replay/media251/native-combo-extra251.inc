static void sync_change251(struct form251 *form,int async,int status);
/* Motif sends the map callback before X reports the popup as viewable.
   Keep its state on this form's binding through nested controller calls. */
static void combo_popup251(Widget w,XtPointer data,XtPointer call) {
    struct binding251 *b=(struct binding251*)data;
    struct form251 *f=b->form;
    XmAnyCallbackStruct *event=(XmAnyCallbackStruct*)call;
    int shown,status;
    if(!event || !attached_form251(f) || f->result!=-2) return;
    shown=event->reason==XmCR_MAP;
    if(b->comboPosted==shown) return;
    b->comboPosted=shown;
    if(f->updating || !f->change) return;
    status=f->change(f->model,COMBO_POPUP_ROW251,NULL,b->index);
    if(status!=INPUT_IDLE251) sync_change251(f,1,status);
}
static void combo_pick251(Widget w,XtPointer data,XtPointer call) {
    struct binding251 *b=(struct binding251 *)data;
    struct form251 *f=b->form;
    const struct combo251 *state=(const struct combo251 *)f->items[b->index].text;
    int pick=0;
    XtVaGetValues(w,XmNuserData,&pick,NULL);
    if(state->owner && state->menu && pick>0) {
        Position x=0,y=0;
        Dimension width=0;
        Window window=XtWindow(XtParent(w));
        XtVaGetValues(w,XmNx,&x,XmNy,&y,XmNwidth,&width,NULL);
        if(state->menu(state->owner,pick-1,window,x+width,y) ||
           !attached_form251(f) || f->result!=-2) return;
    }
    form_change251(w,data,call);
}
static void combo_image251(Widget w,const struct combo251 *state,int index,int selected,const char *text,struct binding251 *b,struct icon_batch251 *batch) {
    struct command251 row={0};
    if(state->owner && state->render) {
        row.icon=state->render(state->owner,index,selected);
        if(!row.icon) {b->form->result=-1;return;}
    }
    if(state->icons) {
        row.icon=state->icons[index];
        row.text=text;
    }
    if(!batch_icon251(w,&row,batch)) b->form->result=-1;
}
