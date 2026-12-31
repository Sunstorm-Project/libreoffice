static int list_op251(Widget w,int operation,int *args) {
    int top=1,count=0,visible=0;
    Position x=0,y=0;
    Dimension width=0,height=0;
    if(XmIsDrawingArea(w)) return tile_op251(w,operation,args);
    if(!XmIsList(w)) return 0;
    XtVaGetValues(w,XmNtopItemPosition,&top,XmNitemCount,&count,XmNvisibleItemCount,&visible,NULL);
    switch(operation) {
    case LISTREAD251:
        args[0]=count?top-1:-1;args[1]=visible;return 1;
    case LISTCURSOR251:
        if(!args || args[0]<0 || args[0]>=count) return 0;
        if(XmListGetKbdItemPos(w)==args[0]+1) return 1;
        return XmListSetKbdItemPos(w,args[0]+1);
    case LISTSCROLL251:
        if(args[0]<0 || args[0]>=count) return 0;
        XmListSetPos(w,args[0]+1);return 1;
    case LISTBOX251:
        if(args[0]<0 || args[0]>=count ||
           !XmListPosToBounds(w,args[0]+1,&x,&y,&width,&height)) return 0;
        args[0]=x;args[1]=y;args[2]=width;args[3]=height;return 1;
    case LISTREDRAW251:
        if(XtIsRealized(w)) XClearArea(display,XtWindow(w),0,0,0,0,True);
        return 1;
    }
    return 0;
}
static void clear_row_mark251(struct widget_binding251 *b) {
    XRectangle *mark=&b->rowMark;
    if(mark->height && XtIsRealized(b->w))
        XClearArea(display,XtWindow(b->w),mark->x,mark->y,mark->width,mark->height,True);
    mark->height=0;
}
static int row_at251(struct widget_binding251 *b,int *args) {
    Widget w=b->w;
    Dimension width,height,rw,rh;
    Position x,y;
    int top,count,visible,pos;
    if(!XmIsList(w) || !XtIsRealized(w)) return 0;
    if(!args) {clear_row_mark251(b);return 1;}
    XtVaGetValues(w,XmNwidth,&width,XmNheight,&height,XmNtopItemPosition,&top,
                  XmNvisibleItemCount,&visible,XmNitemCount,&count,NULL);
    if(!count || args[0]<0 || args[0]>=width || args[1]<0 || args[1]>=height) {
        if(args[2]) clear_row_mark251(b);
        return 0;
    }
    if(args[2] && args[3]) {
        int edge=height<48?height/4:12;
        if(args[1]<edge && top>1) XmListSetPos(w,top-1);
        else if(args[1]>=height-edge && top+visible<=count) XmListSetPos(w,top+1);
    }
    pos=XmListYToPos(w,args[1]);
    if(pos<1 || pos>count || !XmListPosToBounds(w,pos,&x,&y,&rw,&rh) ||
       args[1]<y || args[1]>=y+rh || !rh || !rw) {
        if(args[2]) clear_row_mark251(b);
        return 0;
    }
    if(args[2]) {
        XGCValues values;
        GC gc;
        XRectangle *mark=&b->rowMark;
        if(mark->height && (mark->y!=y || mark->x!=x || mark->width!=rw || mark->height!=rh))
            clear_row_mark251(b);
        mark->x=x;mark->y=y;mark->width=rw;mark->height=rh;
        XtVaGetValues(w,XmNhighlightColor,&values.foreground,NULL);
        if(values.foreground==b->originalBg) values.foreground=b->originalFg;
        gc=XtGetGC(w,GCForeground,&values);
        XDrawRectangle(display,XtWindow(w),gc,x,y,rw-1,rh-1);
        XtReleaseGC(w,gc);
    }
    args[0]=pos-1;
    return 1;
}
