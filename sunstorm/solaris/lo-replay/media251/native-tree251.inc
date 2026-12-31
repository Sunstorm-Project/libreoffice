/* The row prefix reserves space in the active CDE font. Measure it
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
/* Return immediately after notification. A selection handler can retire
   the form or replace the model from inside the Motif callback. */
static void move_tree_cursor251(Widget w,struct form251 *f,int i,int pos) {
    int top=1,visible=1,next=pos-1;
    if(!XmListSetKbdItemPos(w,pos)) {f->result=-1;return;}
    XtVaGetValues(w,XmNtopItemPosition,&top,XmNvisibleItemCount,&visible,NULL);
    if(pos<top) XmListSetPos(w,pos);
    else if(pos>=top+visible) XmListSetBottomPos(w,pos);
    if(f->layout[i].selection && f->layout[i].selection->mode==NOSEL251) {
        if(f->change && !f->change(f->model,LIST_CURSOR_ROW251,(const char*)&next,i))
            f->result=-1;
    } else XmListSelectPos(w,pos,True);
}
static int search_tree251(Widget w,struct form251 *f,int i,XKeyEvent *key) {
    struct listkey251 input={0};
    KeySym sym=NoSymbol;
    int pos;
    if(!f->change || !f->layout[i].ops || f->layout[i].hidden ||
       (key->state&(ControlMask|Mod1Mask|Mod4Mask))) return 0;
    input.length=XLookupString(key,input.bytes,sizeof(input.bytes),&sym,NULL);
    if(input.length<1 || input.length>(int)sizeof(input.bytes) ||
       (unsigned char)input.bytes[0]<=32 || input.bytes[0]==127 ||
       sym==XK_Multi_key || sym==0x1005ff71) return 0;
    input.position=XmListGetKbdItemPos(w);
    input.time=key->time;
    pos=f->change(f->model,LIST_SEARCH_ROW251,(const char*)&input,i);
    if(!pos || pos>f->items[i].length) f->result=-1;
    else if(pos>0 && (pos!=input.position || !XmListPosSelected(w,pos)))
        move_tree_cursor251(w,f,i,pos);
    return 1;
}
static void tree_input251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    struct binding251 *binding=(struct binding251 *)data;
    struct form251 *f=binding->form;
    int i=binding->index,pos,action=0;
    struct treehit251 *hit;
    XmListCallbackStruct cb;
    if(!*dispatch || f->updating || f->result!=-2 || !f->layout || !XtIsSensitive(w)) return;
    if(event->type==MotionNotify) {
        Position x,y;
        Dimension width,height;
        /* Mouse traversal is opt-in. Do not turn a drag, keyboard
           movement, disabled row or the blank area into a menu action. */
        if(!(f->layout[i].count&LIST_HOVER251) || f->layout[i].selection ||
           !XtIsSensitive(w) || (event->xmotion.state&(Button1Mask|Button2Mask|Button3Mask)))
            return;
        pos=XmListYToPos(w,event->xmotion.y);
        if(pos<1 || pos>f->items[i].length || XmListPosSelected(w,pos) ||
           (f->layout[i].hits && f->layout[i].hits[pos-1].disabled) ||
           !XmListPosToBounds(w,pos,&x,&y,&width,&height) ||
           event->xmotion.y<y || event->xmotion.y>=y+height) return;
        XmListSelectPos(w,pos,False);
        memset(&cb,0,sizeof(cb));
        cb.item_position=pos;
        cb.reason=-5; /* reserved between branch/toggle and column events */
        form_change251(w,data,(XtPointer)&cb);
        return;
    }
    if(event->type==KeyPress && search_tree251(w,f,i,&event->xkey)) {
        *dispatch=False;
        return;
    }
    if(event->type==KeyPress && f->layout[i].hits) {
        KeySym key=XLookupKeysym(&event->xkey,0);
        int count=f->items[i].length;
        struct treehit251 *hits=f->layout[i].hits;
        pos=XmListGetKbdItemPos(w);
        if((key==XK_Up || key==XK_Down || key==XK_Home || key==XK_End) &&
           !(event->xkey.state&(ShiftMask|ControlMask|Mod1Mask|Mod4Mask))) {
            int dir=key==XK_Up || key==XK_End?-1:1;
            int target=key==XK_Home?0:key==XK_End?count-1:pos-1+dir;
            if(target>=0 && target<count && hits[target].disabled) {
                int next=enabled_row251(hits,count,pos-1,target,dir);
                *dispatch=False;
                if(next>=0 && next!=pos-1) move_tree_cursor251(w,f,i,next+1);
                return;
            }
        }
        if(pos>0 && pos<=count && hits[pos-1].disabled) {
            /* Leave Tab, Escape, help and navigation to Motif. */
            if(key==XK_F2 || key==XK_Return || key==XK_KP_Enter || key==XK_space)
                *dispatch=False;
            return;
        }
    }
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
    if(hit->disabled) {if(event->type==ButtonPress) *dispatch=False;return;}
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
