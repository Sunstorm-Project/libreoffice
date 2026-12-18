/* A transient child of the dialog's bulletin board. Only the edited
   cell needs a text field, irrespective of the number of rows. */
static void finish_cell251(struct binding251 *b,int commit,int focus) {
    Widget field=b->editor;
    char *text;
    if(!field || b->form->updating) return;
    b->editor=NULL;
    text=commit?XmTextFieldGetString(field):NULL;
    XtUnmanageChild(field);
    XtDestroyWidget(field);
    if(focus) XmProcessTraversal(b->form->widgets[b->index],XmTRAVERSE_CURRENT);
    b->edit_action=commit?-1:-2;
    b->edit_value=text?text:"";
    form_change251(b->form->widgets[b->index],(XtPointer)b,NULL);
    if(text) XtFree(text);
}
static void accept_cell251(Widget w,XtPointer data,XtPointer event) {
    struct binding251 *b=(struct binding251 *)data;
    if(b->editor==w) finish_cell251(b,1,1);
}
static void blur_cell251(Widget w,XtPointer data,XtPointer event) {
    struct binding251 *b=(struct binding251 *)data;
    if(b->editor==w) finish_cell251(b,1,0);
}
static void key_cell251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    if(event->type==KeyPress && XLookupKeysym(&event->xkey,0)==XK_Escape) {
        *dispatch=False;
        finish_cell251((struct binding251 *)data,0,1);
    }
}
static int edit_cell251(struct widget_binding251 *binding,int op,int *args) {
    Widget list=binding->w,board,field;
    struct form251 *f=binding->form;
    struct binding251 *b;
    struct layout251 *l;
    struct celledit251 *request=(struct celledit251 *)args;
    Position x,y,rootx,rooty,bx,by;
    Dimension width,height,limit;
    int i,j,offset=0;
    if(!XmIsList(list) || !XtIsRealized(list)) return 0;
    for(i=0;i<f->count;i++) if(f->widgets[i]==list) break;
    if(i==f->count) return 0;
    b=f->bindings+i;
    if(op==ENDCELL251) {finish_cell251(b,1,1);return 1;}
    if(!request || b->editor || request->row<0 || request->row>=f->items[i].length) return 0;
    l=f->layout+i;
    for(board=XtParent(list);board && !XtIsShell(board);board=XtParent(board))
        if(XtParent(board) && XtIsShell(XtParent(board))) break;
    if(!board || !XmIsBulletinBoard(board)) return 0;
    if(!XmListPosToBounds(list,request->row+1,&x,&y,&width,&height)) {
        XmListSetPos(list,request->row+1);
        if(!XmListPosToBounds(list,request->row+1,&x,&y,&width,&height)) return 0;
    }
    XtVaGetValues(list,XmNwidth,&limit,NULL);
    if(l->ncols) {
        if(request->col<0 || request->col>=l->ncols) return 0;
        for(j=0;j<request->col;j++) if(l->columns[j].visible) offset+=l->columns[j].measured;
        width=l->columns[request->col].measured;
    } else width=limit;
    if(x+offset>=limit) return 0;
    if(width>limit-x-offset) width=limit-x-offset;
    XtTranslateCoords(list,x+offset,y,&rootx,&rooty);
    XtTranslateCoords(board,0,0,&bx,&by);
    field=XtVaCreateWidget("cell",xmTextFieldWidgetClass,board,
        XmNx,rootx-bx,XmNy,rooty-by,XmNwidth,width,XmNheight,height,
        XmNmarginHeight,0,XmNmarginWidth,1,XmNvalue,request->text,NULL);
    b->editor=field;
    XtAddCallback(field,XmNactivateCallback,accept_cell251,(XtPointer)b);
    XtAddCallback(field,XmNlosingFocusCallback,blur_cell251,(XtPointer)b);
    XtInsertEventHandler(field,KeyPressMask,False,key_cell251,(XtPointer)b,XtListHead);
    XtManageChild(field);
    XRaiseWindow(display,XtWindow(field));
    XmProcessTraversal(field,XmTRAVERSE_CURRENT);
    XmTextFieldSetSelection(field,0,XmTextFieldGetLastPosition(field),XtLastTimestampProcessed(display));
    return 1;
}
