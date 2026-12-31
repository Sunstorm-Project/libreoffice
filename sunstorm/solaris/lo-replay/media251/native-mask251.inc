/* Keep expanded replacement bytes alive through the Xt verify callback.
   Shorter edits can reuse the proposed text block directly. */
struct replacement251 {char *bytes;int count,capacity;};
static void replace_insert251(void *context,const char *bytes,int count) {
    struct replacement251 *r=(struct replacement251*)context;
    if(count>r->capacity) {
        r->bytes=XtMalloc(count+1);
        r->bytes[count]=0;
    }
    memcpy(r->bytes,bytes,count);
    r->count=count;
}
/* Convert each edit to mask characters before the text field stores it.
   Commit the proposed model value only from the value-changed callback. */
static void mask_input251(Widget w,XtPointer data,XtPointer call) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    XmTextVerifyCallbackStruct *v=(XmTextVerifyCallbackStruct *)call;
    struct edit251 *e;
    int n,count;
    int i=b->rowPlusOne-1;
    struct form251 *f=b->form;
    if(!b->state || !f || f->updating || !v || !v->doit) return;
    count=v->text?v->text->length:0;
    if(count<0 || (count && !v->text->ptr)) {v->doit=False;return;}
    /* The first line is the proposed edit. Both controller filters and
       masked-field staging must see the same bytes that Xt will store. */
    if(count && i>=0 && i<f->count && f->layout && f->layout[i].value &&
       (f->items[i].kind==FIELD251 || f->items[i].kind==SPIN251 || f->items[i].kind==COMBO251)) {
        for(n=0;n<count;n++) if(v->text->ptr[n]=='\r' || v->text->ptr[n]=='\n') {
            if(!n) {v->doit=False;return;}
            v->text->length=count=n;
            break;
        }
    }
    if(count && i>=0 && f->layout && f->layout[i].count &&
       (f->items[i].kind==FIELD251 || f->items[i].kind==SPIN251 || f->items[i].kind==COMBO251)) {
        struct replacement251 r={v->text->ptr,count,count};
        struct insert251 input={v->text->ptr,count,&r,replace_insert251};
        int ok=attached_form251(f) && f->change &&
            f->change(f->model,i,(const char*)&input,ENTRY_INSERT251)==1;
        if(!ok || !attached_form251(f) || f->result!=-2 || !b->state) {
            if(r.count>count) {memset(r.bytes,0,r.count);XtFree(r.bytes);}
            v->doit=False;return;
        }
        if(r.count>count) {
            if(b->insertBuffer) XtFree(b->insertBuffer);
            b->insertBuffer=v->text->ptr=r.bytes;
        }
        v->text->length=count=r.count;
    }
    /* Deleting a suggested suffix must not immediately complete it again. */
    b->lastInsert=count>0 && i>=0 && (f->items[i].kind==COMBO251 ||
        (f->items[i].kind==FIELD251 && f->layout && f->layout[i].count)) &&
        v->endPos==XmTextFieldGetLastPosition(w);
    if(!(e=b->state->edit) || !e->stage) return;
    if(b->state->style && b->state->style->overwrite && count>0 &&
       v->startPos==v->endPos && v->event && v->event->type==KeyPress &&
       v->endPos<XmTextFieldGetLastPosition(w)) ++v->endPos;
    n=e->stage(e->owner,v->startPos,v->endPos,count?v->text->ptr:NULL,count);
    if(n<0 || n>count) {
        if(count) memset(v->text->ptr,0,count);
        v->doit=False;return;
    }
    if(count) {
        memset(v->text->ptr,'*',count);
        v->text->length=n;
    }
}
