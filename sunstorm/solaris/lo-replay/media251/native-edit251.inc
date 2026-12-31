#include "native-mask251.inc"
static int edit_op251(struct widget_binding251 *b,int operation) {
    struct edit251 *e=b->state->edit;
    Widget w=b->w;
    int multi=XmIsText(w),saved;
    XmTextPosition a,c,lo,hi;
    Boolean selected;
    if(!e || (!multi && !XmIsTextField(w))) return 0;
    switch(operation) {
    case EDITCONFIG251:
        XtVaSetValues(w,XmNeditable,e->editable,XmNcolumns,e->columns,
                      XmNmaxLength,e->limit>0?e->limit:2147483647,NULL);
        return 1;
    case MASK251:
        if(multi) return 0;
        /* fall through */
    case WRITETEXT251:
        if(!e->value || !b->form) return 0;
        if(b->rowPlusOne>0 && b->rowPlusOne<=b->form->count) {
            struct item251 *a=b->form->items+b->rowPlusOne-1;
            if(a->kind==COMBO251) a->select_all&=~COMBO_TEXT251;
            else if(a->kind==FIELD251 || a->kind==SPIN251 || a->kind==MULTILINE251)
                a->text=e->value;
        }
        saved=b->form->updating;
        b->form->updating=1;
        if(multi) XmTextSetString(w,(char *)e->value);
        else XmTextFieldSetString(w,(char *)e->value);
        b->form->updating=saved;
        return 1;
    case READTEXT251:
        c=multi?XmTextGetInsertionPosition(w):XmTextFieldGetInsertionPosition(w);
        selected=multi?XmTextGetSelectionPosition(w,&lo,&hi):XmTextFieldGetSelectionPosition(w,&lo,&hi);
        e->cursor=c;
        e->anchor=selected?(c==lo?hi:lo):c;
        return 1;
    case SELECTTEXT251:
        a=e->anchor;c=e->cursor;
        lo=a<c?a:c;hi=a<c?c:a;
        if(multi) {
            if(lo==hi) XmTextClearSelection(w,CurrentTime);
            else XmTextSetSelection(w,lo,hi,CurrentTime);
            XmTextSetInsertionPosition(w,c);
        } else {
            if(lo==hi) XmTextFieldClearSelection(w,CurrentTime);
            else XmTextFieldSetSelection(w,lo,hi,CurrentTime);
            XmTextFieldSetInsertionPosition(w,c);
        }
        return 1;
    }
    return 0;
}
