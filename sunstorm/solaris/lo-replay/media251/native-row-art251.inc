/* Scope all borrowed CDE colors and drawing resources to this traversal.
   Another expose must observe a changed desktop palette immediately. */
struct row_paint251 {
    GC gc;
    Pixel fg,bg;
    XColor ink[5];
    int haveInk;
};
static void draw_cell_text251(struct row_paint251 *paint,Widget w,XmFontList font,
    const char *text,int align,int x,int y,int width,int height,struct rowstyle251 *style) {
    Pixel bg=paint->bg,fg=paint->fg;
    GC gc;
    XmString label;
    XRectangle clip;
    if(!text || !font || width<1 || height<1) return;
    if(style->selected) {Pixel tmp=bg;bg=fg;fg=tmp;}
    else if(style->rgb>=0) {
        if(!paint->haveInk) paint->haveInk=read_ink251(w,fg,bg,paint->ink);
        if(paint->haveInk) fg=choose_ink251(paint->ink,style->rgb);
    }
    if(!paint->gc) paint->gc=XCreateGC(display,XtWindow(w),0,NULL);
    gc=paint->gc;
    if(!gc) return;
    clip.x=x;clip.y=y;clip.width=width;clip.height=height;
    XSetClipRectangles(display,gc,0,0,&clip,1,Unsorted);
    XSetForeground(display,gc,bg);
    XFillRectangle(display,XtWindow(w),gc,x,y,width,height);
    if(!style->custom && *text) {
        int alignment=align==2?XmALIGNMENT_END:align==1?XmALIGNMENT_CENTER:XmALIGNMENT_BEGINNING;
        label=XmStringCreateLtoR((char *)text,XmFONTLIST_DEFAULT_TAG);
        XSetForeground(display,gc,fg);
        XmStringDraw(display,XtWindow(w),font,label,gc,x,y,width,alignment,XmSTRING_DIRECTION_L_TO_R,&clip);
        if(style->bold)
            XmStringDraw(display,XtWindow(w),font,label,gc,x+1,y,width,alignment,XmSTRING_DIRECTION_L_TO_R,&clip);
        XmStringFree(label);
    }
}
#include "native-tree-marks251.inc"
/* Defer until XmList finishes its own expose. A single pending redraw
   covers a batch of input, scrollbar and expose events. */
static void paint_rows251(XtPointer data,XtIntervalId *id) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    Widget w=b->w;
    struct widgetops251 *ops=b->state;
    struct layout251 *l;
    int i,top,count,visible,j,cols;
    XmFontList fonts=NULL;
    struct paint_target251 attrs;
    int depth=0;
    struct paint_cache251 cache;
    struct row_paint251 paint={0};
    int haveAttrs=0;
    b->artTimer=0;
    if(!w || !ops || !ops->art || !XtIsRealized(w) || !XtIsManaged(w)) return;
    i=bound_row251(b);
    if(i<0) return;
    l=b->form->layout+i;
    XtVaGetValues(w,XmNtopItemPosition,&top,XmNitemCount,&count,XmNvisibleItemCount,&visible,
        XmNfontList,&fonts,XmNforeground,&paint.fg,XmNbackground,&paint.bg,
        XmNdepth,&depth,XmNcolormap,&attrs.colormap,NULL);
    attrs.visual=DefaultVisualOfScreen(XtScreen(w));
    cols=l->ncols?l->ncols:1;
    for(i=top;i<=count && i<top+visible;i++) {
        Position x,y;
        Dimension width,height;
        int offset=0,size,prefix=0,selected;
        struct treehit251 *hit=l->hits?l->hits+i-1:NULL;
        const char *cell=hit?hit->row:NULL;
        if(!XmListPosToBounds(w,i,&x,&y,&width,&height)) continue;
        size=height>16?16:height;
        if(!size) continue;
        if(hit) {
            prefix=hit->indent+4*((hit->toggle&1)+!!hit->branch);
            if(l->ncols) cell+=strlen(cell)+1;
            else cell+=prefix;
        }
        selected=XmListPosSelected(w,i);
        for(j=0;j<cols;j++) {
            struct canvas251 *c;
            struct rowstyle251 style={0};
            int dx=offset,align=0,mark=0;
            const char *text=cell;
            if(l->ncols) {
                if(!cell) break;
                mark=*cell&MARK_CELL251;
                align=(*cell&15)?(*cell&15)-1:l->columns[j].align;
                text=cell+1;
                cell=text+strlen(text)+1;
                if(!l->columns[j].visible) continue;
                offset+=l->columns[j].measured;
            } else offset=width;
            if(!j && prefix && fonts) dx+=prefix_width251(fonts,hit->row,prefix);
            if(mark && fonts) {
                dx+=prefix_width251(fonts,text,4);
                text+=4;
            }
            style.width=offset-dx;style.height=height;style.rgb=-1;
            if(style.width<1) continue;
            style.selected=selected;
            c=ops->art(ops->artOwner,i-1,j,size,&style);
            if(style.custom || style.bold || style.rgb>=0)
                draw_cell_text251(&paint,w,fonts,text,align,x+dx,y,style.width,height,&style);
            if(!c) continue;
            if(!haveAttrs) {
                if(depth!=8 || DefaultDepthOfScreen(XtScreen(w))!=8) goto failed;
                begin_paint251(&cache);
                haveAttrs=1;
            }
            /* Match the selected label and tree marks, including the
               transparent parts of the row's image. */
            cache.foreground=selected?paint.bg:paint.fg;
            cache.background=selected?paint.fg:paint.bg;
            if(!c->begin(c->data,c->width,c->height,0,0,c->width,c->height)) goto failed;
            if(!paint_at251(XtWindow(w),c,&attrs,0,0,c->width,c->height,x+dx,y+(height-c->height)/2,&cache)) {
                c->end(c->data);
                goto failed;
            }
            c->end(c->data);
        }
        if(hit && fonts && (hit->branch || hit->toggle))
            paint_marks251(&paint,w,l,fonts,hit,x,y,height,selected);
    }
    goto done;
failed:
    fprintf(stderr,"Motif row image failed at row %d, column %d\n",i,j+1);
    b->form->result=-1;
done:
    if(paint.gc) XFreeGC(display,paint.gc);
    if(haveAttrs) end_paint251(&cache);
}
static void hide_row_tip251(struct widget_binding251 *b) {
    if(b->tipTimer) {XtRemoveTimeOut(b->tipTimer);b->tipTimer=0;}
    if(b->tipShell) {XtDestroyWidget(b->tipShell);b->tipShell=NULL;}
}
static void show_row_tip251(XtPointer data,XtIntervalId *id) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    Widget w=b->w,label;
    Window root,child;
    int x,y,rx,ry,pos;
    unsigned mask;
    const char *text;
    Dimension width,height;
    b->tipTimer=0;
    if(!w || !b->state || !b->state->tip || !XtIsRealized(w) ||
       !XQueryPointer(display,XtWindow(w),&root,&child,&rx,&ry,&x,&y,&mask)) return;
    if(mask&(Button1Mask|Button2Mask|Button3Mask)) return;
    XtVaGetValues(w,XmNwidth,&width,XmNheight,&height,NULL);
    if(x<0 || y<0 || x>=width || y>=height) return;
    pos=b->watchingRows==2?tile_at251(tiles251(w),x,y)+1:
        b->watchingRows==1?XmListYToPos(w,y):0;
    if(b->form && b->rowPlusOne>0 && b->form->items[b->rowPlusOne-1].kind==TOOLS251) {
        Widget item=child?XtWindowToWidget(display,child):NULL;
        // Resolve the live widget only on dwell. An intervening remount
        // or button insertion invalidates the original screen position.
        if(!item || XtParent(item)!=w || !XtIsManaged(item) || XmIsRowColumn(item)) return;
        XtVaGetValues(item,XmNuserData,&pos,NULL);
        if(pos<=0 || pos>b->form->items[b->rowPlusOne-1].length) return;
    }
    text=b->state->tip(b->state->artOwner,pos>0?pos-1:-1);
    if(!text || !*text) return;
    b->tipShell=XtVaCreatePopupShell("rowHelp",overrideShellWidgetClass,w,XtNallowShellResize,True,NULL);
    label=XtVaCreateManagedWidget("help",xmLabelWidgetClass,b->tipShell,NULL);
    {
        XmString caption=XmStringCreateLtoR((char *)text,XmFONTLIST_DEFAULT_TAG);
        XtVaSetValues(label,XmNlabelString,caption,NULL);
        XmStringFree(caption);
    }
    XtVaGetValues(label,XmNwidth,&width,XmNheight,&height,NULL);
    if(rx+width>WidthOfScreen(XtScreen(w))) rx=WidthOfScreen(XtScreen(w))-width;
    ry+=18;
    if(ry+height>HeightOfScreen(XtScreen(w))) ry-=height+24;
    XtVaSetValues(b->tipShell,XtNx,rx<0?0:rx,XtNy,ry<0?0:ry,NULL);
    XtPopup(b->tipShell,XtGrabNone);
}
/* Ordinary controls need no list traversal or scrollbar observers. */
static void help_input251(Widget w,XtPointer data,XEvent *ev,Boolean *dispatch) {
    struct widget_binding251 *b=(struct widget_binding251*)data;
    if(!b->state || b->watchingRows) return;
    hide_row_tip251(b);
    if(b->state->tip && (ev->type==EnterNotify || ev->type==MotionNotify))
        b->tipTimer=XtAppAddTimeOut(ctx,600,show_row_tip251,data);
}
static void watch_help_control251(struct widget_binding251 *b,int want) {
    EventMask events=EnterWindowMask|LeaveWindowMask|PointerMotionMask|
        ButtonPressMask|KeyPressMask|StructureNotifyMask;
    hide_row_tip251(b);
    if(b->watchingHelp==!!want) return;
    b->watchingHelp=!!want;
    if(want) XtAddEventHandler(b->w,events,False,help_input251,(XtPointer)b);
    else XtRemoveEventHandler(b->w,events,False,help_input251,(XtPointer)b);
}
/* Toolbar buttons own X windows. Listen on the buttons themselves to
   catch sibling crossings and clicks. The toolbar owns one dwell timer
   and all the child handlers have the lifetime of this Xt hierarchy. */
static void watch_tool_items251(struct widget_binding251 *b) {
    WidgetList children;
    Cardinal n,i;
    XtVaGetValues(b->w,XmNchildren,&children,XmNnumChildren,&n,NULL);
    for(i=0;i<n;i++) {
        Widget child=children[i];
        if(!XtIsWidget(child) || XmIsRowColumn(child)) continue;
        XtAddEventHandler(child,EnterWindowMask|LeaveWindowMask|PointerMotionMask|
            ButtonPressMask|KeyPressMask|StructureNotifyMask,False,help_input251,(XtPointer)b);
    }
}
static void queue_rows251(struct widget_binding251 *b) {
    if(b && b->state && b->state->art && !b->artTimer)
        b->artTimer=XtAppAddTimeOut(ctx,0,paint_rows251,(XtPointer)b);
}
static void row_input251(Widget w,XtPointer data,XEvent *ev,Boolean *dispatch) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    if(!b->state || !b->state->art) return;
    if(ev->type!=Expose) hide_row_tip251(b);
    if(ev->type==MotionNotify && !(ev->xmotion.state&Button1Mask)) {
        if(b->state->tip) b->tipTimer=XtAppAddTimeOut(ctx,600,show_row_tip251,data);
    } else if(ev->type!=LeaveNotify && b->watchingRows!=2) queue_rows251(b);
}
static void row_scroll251(Widget w,XtPointer data,XtPointer call) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    hide_row_tip251(b);
    queue_rows251(b);
}
static void watch_rows251(struct widget_binding251 *b,int attach) {
    int i;
    if(!attach) {
        if(b->artTimer) XtRemoveTimeOut(b->artTimer);
        b->artTimer=0;
        hide_row_tip251(b);
    }
    if(attach) XtAddEventHandler(b->w,ExposureMask|StructureNotifyMask|PointerMotionMask|LeaveWindowMask|
        ButtonPressMask|ButtonReleaseMask|KeyPressMask,False,row_input251,(XtPointer)b);
    for(i=0;i<2;i++) {
        Widget bar=find_bar251(b->w,i);
        if(!bar) continue;
        if(attach) {
            XtAddCallback(bar,XmNvalueChangedCallback,row_scroll251,(XtPointer)b);
            XtAddCallback(bar,XmNdragCallback,row_scroll251,(XtPointer)b);
        } else {
            XtRemoveCallback(bar,XmNvalueChangedCallback,row_scroll251,(XtPointer)b);
            XtRemoveCallback(bar,XmNdragCallback,row_scroll251,(XtPointer)b);
        }
    }
}
