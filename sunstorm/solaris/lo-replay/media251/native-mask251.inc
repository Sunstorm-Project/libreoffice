/* Convert each edit to mask characters before the text field stores it.
   Commit the proposed model value only from the value-changed callback. */
static void mask_input251(Widget w,XtPointer data,XtPointer call) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    XmTextVerifyCallbackStruct *v=(XmTextVerifyCallbackStruct *)call;
    struct edit251 *e;
    int n,count;
    if(!b->state || !(e=b->state->edit) || !e->stage || b->form->updating || !v || !v->doit) return;
    count=v->text?v->text->length:0;
    if(count<0 || (count && !v->text->ptr)) {v->doit=False;return;}
    if(b->state->style && b->state->style->overwrite && count>0 &&
       v->startPos==v->endPos && v->event && v->event->type==KeyPress &&
       v->endPos<XmTextFieldGetLastPosition(w)) ++v->endPos;
    n=e->stage(e->owner,v->startPos,v->endPos,count?v->text->ptr:NULL,count);
    if(n<0 || n>count) {v->doit=False;return;}
    if(count) {
        memset(v->text->ptr,'*',count);
        v->text->length=n;
    }
}
