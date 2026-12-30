/* The row prefix is drawn by XmList in the active CDE font. Measure it
   with that same font list, rather than assuming fixed-width characters. */
static int prefix_width251(XmFontList fonts,const char *row,int n) {
    char *text=XtMalloc(n+1);
    XmString label;
    int width;
    memcpy(text,row,n);text[n]=0;
    label=XmStringCreateLtoR(text,XmFONTLIST_DEFAULT_TAG);
    width=XmStringWidth(fonts,label);
    XmStringFree(label);XtFree(text);
    return width;
}
static int toggle_at251(struct layout251 *,XmFontList,const char *,int);
static void tree_input251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    struct binding251 *binding=(struct binding251 *)data;
    struct form251 *f=binding->form;
    int i=binding->index,pos,action=0;
    struct treehit251 *hit;
    XmListCallbackStruct cb;
    if(f->updating || !f->layout) return;
    if(event->type==KeyPress && XLookupKeysym(&event->xkey,0)==XK_F2) {
        pos=XmListGetKbdItemPos(w);
        if(pos>0 && pos<=f->items[i].length) {
            *dispatch=False;
            binding->edit_action=pos-1;
            binding->edit_column=-1;
            binding->edit_value="";
            form_change251(w,data,NULL);
        }
        return;
    }
    if(!f->layout[i].hits) return;
    if(event->type==KeyPress) pos=XmListGetKbdItemPos(w);
    else if(event->type==ButtonPress && event->xbutton.button==Button1)
        pos=XmListYToPos(w,event->xbutton.y);
    else return;
    if(pos<1 || pos>f->items[i].length) return;
    hit=f->layout[i].hits+pos-1;
    if(hit->disabled) {*dispatch=False;return;}
    if(event->type==KeyPress) {
        KeySym sym=XLookupKeysym(&event->xkey,0);
        if(hit->branch && sym==XK_Left) action=1;
        if(hit->branch && sym==XK_Right) action=2;
        if(hit->toggle && sym==XK_space) {
            if(hit->toggle&1) action=3;
            else {
                int col=toggle_at251(f->layout+i,NULL,hit->row,0);
                if(col>=0) action=6+col;
            }
        }
    } else if(hit->branch || hit->toggle) {
        Position x,y;
        Dimension width,height;
        XmFontList fonts=NULL;
        int n=hit->indent,dx;
        if(!XmListPosToBounds(w,pos,&x,&y,&width,&height)) return;
        XtVaGetValues(w,XmNfontList,&fonts,NULL);
        if(!fonts) return;
        dx=event->xbutton.x-x;
        if(dx<0 || (n && dx<prefix_width251(fonts,hit->row,n))) return;
        if(hit->branch && dx<prefix_width251(fonts,hit->row,n+3)) action=4;
        if(hit->branch) n+=4;
        if(!action && (hit->toggle&1) && dx>=prefix_width251(fonts,hit->row,n) &&
           dx<prefix_width251(fonts,hit->row,n+3)) action=3;
        if(!action && (hit->toggle&2)) {
            int col=toggle_at251(f->layout+i,fonts,hit->row,dx);
            if(col>=0) action=6+col;
        }
    }
    if(!action) return;
    *dispatch=False;
    memset(&cb,0,sizeof(cb));cb.item_position=pos;cb.reason=-action;
    form_change251(w,data,(XtPointer)&cb);
}
static void sync_selection251(Widget w,struct selection251 *s,int count,int choice) {
    unsigned char policy,wanted;
    int i,changed=0;
    if(s && !s->dirty) return;
    if(s) s->dirty=0;
    wanted=s && s->mode!=NOSEL251?XmEXTENDED_SELECT:XmBROWSE_SELECT;
    XtVaGetValues(w,XmNselectionPolicy,&policy,NULL);
    if(!s || s->mode==NOSEL251) {
        if(policy!=wanted) {
            XmListDeselectAllItems(w);
            XtVaSetValues(w,XmNselectionPolicy,wanted,NULL);
        }
        if(s || choice<0) XmListDeselectAllItems(w);
        else if(!XmListPosSelected(w,choice+1)) {
            XmListSelectPos(w,choice+1,False);
            XmListSetPos(w,choice+1);
        }
        return;
    }
    /* XmEXTENDED_SELECT replaces the prior selection on SelectPos.
       Use multiple mode only for the duration of a programmatic delta. */
    for(i=0;i<count;i++) {
        int on=s->flags[s->visible?s->visible[i]:i];
        if(on==!!XmListPosSelected(w,i+1)) continue;
        if(!changed) {
            XtVaSetValues(w,XmNselectionPolicy,XmMULTIPLE_SELECT,NULL);
            changed=1;
        }
        if(on) XmListSelectPos(w,i+1,False);
        else XmListDeselectPos(w,i+1);
    }
    if(changed || policy!=wanted) XtVaSetValues(w,XmNselectionPolicy,wanted,NULL);
}
