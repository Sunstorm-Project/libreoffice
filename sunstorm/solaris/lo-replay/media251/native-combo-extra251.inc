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
        if(state->menu(state->owner,pick-1,window,x+width,y)) return;
    }
    form_change251(w,data,call);
}
static void combo_image251(Widget w,const struct combo251 *state,int index,int selected,const char *text,struct binding251 *b) {
    struct command251 row={0};
    if(state->owner && state->render) {
        row.icon=state->render(state->owner,index,selected);
        if(!row.icon) {b->form->result=-1;return;}
    }
    if(state->icons) {
        row.icon=state->icons[index];
        row.text=text;
    }
    if(!command_icon251(w,&row)) b->form->result=-1;
}
