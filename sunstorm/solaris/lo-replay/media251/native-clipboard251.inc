/* SPDX-License-Identifier: MPL-2.0 */
/* Use the same Motif selection and verification path for Weld actions,
   CDE editing keys and editable combo boxes. Never export model text. */
static int text_clipboard251(struct widget_binding251 *b,int op,Time timestamp) {
    Widget w=b->w;
    int multi=XmIsText(w);
    if(!b->state || (!multi && !XmIsTextField(w))) return 0;
    if(op!=COPY251 && op!=CUT251 && op!=PASTE251) return 0;
    if(op!=PASTE251 && b->state->edit && b->state->edit->stage) return 1;
    if(op!=COPY251 && !(multi?XmTextGetEditable(w):XmTextFieldGetEditable(w))) return 1;
    /* An empty selection or unavailable clipboard is an ordinary no-op.
       Cut and paste may dispatch a callback that destroys the binding. */
    if(multi) {
        if(op==COPY251) XmTextCopy(w,timestamp);
        else if(op==CUT251) XmTextCut(w,timestamp);
        else XmTextPaste(w);
    } else {
        if(op==COPY251) XmTextFieldCopy(w,timestamp);
        else if(op==CUT251) XmTextFieldCut(w,timestamp);
        else XmTextFieldPaste(w);
    }
    return 1;
}
static int clipboard_key251(KeySym base,KeySym other,unsigned state) {
    unsigned mods=state&(ControlMask|ShiftMask|Mod1Mask|Mod4Mask);
    if(!mods) {
        switch(sun251_key(base,other)) {
        case 0x1005ff72: return COPY251;
        case 0x1005ff74: return PASTE251;
        case 0x1005ff75: return CUT251;
        }
    } else if(mods==ControlMask) {
        switch(base) {
        case XK_c: case XK_C: case XK_Insert: return COPY251;
        case XK_x: case XK_X: return CUT251;
        case XK_v: case XK_V: return PASTE251;
        }
    } else if(mods==ShiftMask) {
        if(base==XK_Insert) return PASTE251;
        if(base==XK_Delete) return CUT251;
    }
    return 0;
}
static void clipboard_input251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    struct widget_binding251 *b=(struct widget_binding251*)data;
    KeySym key,other=NoSymbol;
    int op;
    if(!*dispatch || event->type!=KeyPress || !b->state || !XtIsSensitive(w) ||
       !attached_form251(b->form) || b->form->result!=-2 || b->form->updating) return;
    key=XLookupKeysym(&event->xkey,0);
    if(key>=0xffc8 && key<=0xffd1) other=XLookupKeysym(&event->xkey,2);
    op=clipboard_key251(key,other,event->xkey.state);
    if(!op) return;
    *dispatch=False;
    text_clipboard251(b,op,event->xkey.time);
}
