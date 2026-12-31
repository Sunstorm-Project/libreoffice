/* SPDX-License-Identifier: MPL-2.0 */
/* One Motif work area and a scrollbar per icon view. Keep coordinates
   viewport-relative even for models larger than an X window. */
struct tile_view251 {
    struct binding251 *binding;
    Widget area,bar;
    int columns,rows,width,height,top,pressed,last,choice,anchor,cursor;
    int focused;
    Time when;
};
static struct tile_view251 *tiles251(Widget w) {
    struct tile_view251 *v=NULL;
    XtVaGetValues(w,XmNuserData,&v,NULL);
    return v;
}
static int tile_at251(struct tile_view251 *v,int x,int y) {
    int i;
    if(!v || !v->binding || x<0 || y<0 || v->width<=0 || v->height<=0 ||
       x/v->width>=v->columns) return -1;
    i=(v->top+y/v->height)*v->columns+x/v->width;
    return i<v->binding->form->items[v->binding->index].length?i:-1;
}
static void tile_config251(struct tile_view251 *v,int reveal) {
    struct binding251 *b=v->binding;
    struct layout251 *l;
    Dimension width,height;
    int total,size,maximum,step,count,cols;
    if(!b) return;
    l=b->form->layout+b->index;
    count=b->form->items[b->index].length;
    XtVaGetValues(v->area,XmNwidth,&width,XmNheight,&height,NULL);
    size=l->vertical;
    if(size<1) {b->form->result=-1;return;}
    cols=l->count>>LIST_COLUMNS_SHIFT251;
    v->columns=cols?cols:(width/size?width/size:1);
    if(width && v->columns>width) v->columns=width;
    v->width=width/v->columns;
    if(v->width<1) v->width=1;
    v->height=size;
    v->rows=height/size;
    if(v->rows<1) v->rows=1;
    total=count?1+(count-1)/v->columns:0;
    maximum=total>v->rows?total:v->rows;
    if(reveal>=0 && reveal<count) {
        int row=reveal/v->columns;
        if(row<v->top) v->top=row;
        else if(row>=v->top+v->rows) v->top=row-v->rows+1;
    }
    if(v->top>maximum-v->rows) v->top=maximum-v->rows;
    if(v->top<0) v->top=0;
    step=v->rows>1?v->rows-1:1;
    XtVaSetValues(v->bar,XmNmaximum,maximum,XmNsliderSize,v->rows,
                  XmNpageIncrement,step,XmNvalue,v->top,NULL);
    XtSetSensitive(v->bar,total>v->rows);
}
static void tile_repaint251(struct tile_view251 *v) {
    if(v->binding && XtIsRealized(v->area))
        XClearArea(display,XtWindow(v->area),0,0,0,0,True);
}
static void tile_damage251(struct tile_view251 *v,int i) {
    int y;
    if(i<0 || !v->columns || !XtIsRealized(v->area)) return;
    y=i/v->columns-v->top;
    if(y>=0 && y<=v->rows)
        XClearArea(display,XtWindow(v->area),(i%v->columns)*v->width,y*v->height,
                   v->width,v->height,True);
}
static void tile_cursor251(struct tile_view251 *v,int i) {
    int old=v->cursor,top=v->top;
    v->cursor=i;
    if(i>=0 && (i/v->columns<top || i/v->columns>=top+v->rows)) tile_config251(v,i);
    if(v->top!=top) tile_repaint251(v);
    else if(v->focused && old!=i) {
        tile_damage251(v,old);
        tile_damage251(v,i);
    }
}
/* Target is a zero-based position. At a page boundary use the last
   available row in the requested direction, never jump behind the cursor. */
static int enabled_row251(const struct treehit251 *hits,int count,int old,int target,int dir) {
    int i;
    if(!count) return -1;
    if(target<0) target=0;
    if(target>=count) target=count-1;
    if(!hits) return target;
    for(i=target;i>=0 && i<count;i+=dir) if(!hits[i].disabled) return i;
    if(old>=0 && old<count)
        for(i=target-dir;i>=0 && i<count && (i-old)*dir>=0;i-=dir)
            if(!hits[i].disabled) return i;
    return -1;
}
static void tile_scroll251(Widget w,XtPointer data,XtPointer call) {
    struct tile_view251 *v=(struct tile_view251*)data;
    if(!v->binding) return;
    v->top=((XmScrollBarCallbackStruct*)call)->value;
    v->pressed=-1;
    tile_repaint251(v);
}
static void tile_resize251(Widget w,XtPointer data,XtPointer call) {
    struct tile_view251 *v=(struct tile_view251*)data;
    tile_config251(v,v->cursor);
    tile_repaint251(v);
}
static void tile_paint251(Widget w,XtPointer data,XtPointer call) {
    struct tile_view251 *v=(struct tile_view251*)data;
    struct binding251 *b=v->binding;
    struct layout251 *l;
    struct item251 *a;
    struct paint_cache251 cache;
    struct paint_target251 attrs;
    XmFontList fonts=NULL;
    Dimension height;
    Pixel ink,paper;
    int start,end,i;
    XmDrawingAreaCallbackStruct *event=(XmDrawingAreaCallbackStruct*)call;
    XExposeEvent *damage=event && event->event && event->event->type==Expose?
        &event->event->xexpose:NULL;
    GC gc;
    if(!b || !XtIsRealized(w) || !v->columns) return;
    l=b->form->layout+b->index;
    a=b->form->items+b->index;
    XtVaGetValues(w,XmNbackground,&paper,XmNforeground,&ink,XmNheight,&height,
                  XmNcolormap,&attrs.colormap,NULL);
    XtVaGetValues(XtParent(w),XmNlabelFontList,&fonts,NULL);
    attrs.visual=DefaultVisualOfScreen(XtScreen(w));
    if(!height || !a->length) return;
    if(!l->hits) {b->form->result=-1;return;}
    start=v->top*v->columns;
    end=start+(1+(height-1)/v->height)*v->columns;
    if(end>a->length) end=a->length;
    gc=XCreateGC(display,XtWindow(w),0,NULL);
    if(!gc) {b->form->result=-1;return;}
    begin_paint251(&cache);
    for(i=start;i<end;++i) {
        struct treehit251 *hit=l->hits+i;
        int x=(i%v->columns)*v->width,y=(i/v->columns-v->top)*v->height;
        int selected=l->selection && l->selection->flags ?
            l->selection->flags[l->selection->visible?l->selection->visible[i]:i] : i==a->checked;
        int side=(v->width<v->height?v->width:v->height)-6;
        int imageHeight=v->height;
        struct canvas251 *image=NULL;
        struct rowstyle251 style={0};
        XmString text=NULL;
        Dimension tw=0,th=0;
        if(damage && (x>=damage->x+damage->width || y>=damage->y+damage->height ||
                      x+v->width<=damage->x || y+v->height<=damage->y)) continue;
        cache.foreground=selected?paper:ink;
        cache.background=selected?ink:paper;
        XSetForeground(display,gc,cache.background);
        XFillRectangle(display,XtWindow(w),gc,x,y,v->width,v->height);
        if(hit->row && *hit->row && fonts) {
            text=XmStringCreateLocalized((char*)hit->row);
            XmStringExtent(fonts,text,&tw,&th);
            imageHeight-=th+2;
            if(side>imageHeight-4) side=imageHeight-4;
        }
        if(side>0 && hit->image && l->ops && l->ops->art) {
            style.width=style.height=side;style.rgb=-1;style.selected=selected;
            image=l->ops->art(l->ops->artOwner,i,0,side,&style);
            if(!image || !image->begin(image->data,image->width,image->height,0,0,image->width,image->height)) {
                b->form->result=-1;
            } else {
                int iw=image->width<side?image->width:side;
                int ih=image->height<side?image->height:side;
                if(!paint_at251(XtWindow(w),image,&attrs,0,0,iw,ih,x+(v->width-iw)/2,
                                y+(imageHeight-ih)/2,&cache)) b->form->result=-1;
                image->end(image->data);
            }
        }
        XSetForeground(display,gc,cache.foreground);
        XSetBackground(display,gc,cache.background);
        if(text) {
            if(v->width>4 && v->height>th) {
                XRectangle clip={(short)(x+2),(short)y,(unsigned short)(v->width-4),(unsigned short)v->height};
                XmStringDraw(display,XtWindow(w),fonts,text,gc,x+2,
                    y+(image?v->height-th-1:(v->height-th)/2),v->width-4,
                    XmALIGNMENT_CENTER,XmSTRING_DIRECTION_L_TO_R,&clip);
            }
            XmStringFree(text);
        }
        if(selected && v->width>3 && v->height>3)
            XDrawRectangle(display,XtWindow(w),gc,x+1,y+1,v->width-3,v->height-3);
        if(v->focused && i==v->cursor && v->width>6 && v->height>6) {
            XSetLineAttributes(display,gc,1,LineOnOffDash,CapButt,JoinMiter);
            XDrawRectangle(display,XtWindow(w),gc,x+2,y+2,v->width-5,v->height-5);
            XSetLineAttributes(display,gc,0,LineSolid,CapButt,JoinMiter);
        }
    }
    end_paint251(&cache);
    XFreeGC(display,gc);
}
static int tile_op251(Widget w,int operation,int *args) {
    struct tile_view251 *v=tiles251(w);
    int count,i;
    if(!v || !v->binding || !v->columns) return 0;
    count=v->binding->form->items[v->binding->index].length;
    if(operation==LISTREDRAW251) {tile_repaint251(v);return 1;}
    if(!args) return 0;
    if(operation==LISTREAD251) {
        args[0]=count?v->top*v->columns:-1;
        args[1]=v->rows*v->columns;
        return 1;
    }
    i=args[0];
    if(i<0 || i>=count) return 0;
    if(operation==LISTCURSOR251) {
        v->anchor=i;
        tile_cursor251(v,i);
        return 1;
    }
    if(operation==LISTSCROLL251) {
        tile_config251(v,i);
        tile_repaint251(v);
        return 1;
    }
    if(operation!=LISTBOX251) return 0;
    args[0]=(i%v->columns)*v->width;
    args[1]=(i/v->columns-v->top)*v->height;
    args[2]=v->width;args[3]=v->height;
    return 1;
}
static void tile_input251(Widget w,XtPointer data,XEvent *ev,Boolean *dispatch) {
    struct tile_view251 *v=(struct tile_view251*)data;
    struct binding251 *b=v->binding;
    struct item251 *a;
    struct layout251 *l;
    XmListCallbackStruct cb;
    int i,step=1,activate=0,moveOnly=0,all=0;
    int *positions=NULL;
    unsigned state;
    if(!*dispatch || !b || b->form->updating || b->form->result!=-2 ||
       !v->columns || !XtIsSensitive(w)) return;
    a=b->form->items+b->index;l=b->form->layout+b->index;
    if(a->length && !l->hits) {b->form->result=-1;return;}
    if(ev->type==FocusIn || ev->type==FocusOut) {
        if(ev->xfocus.mode==NotifyGrab || ev->xfocus.mode==NotifyUngrab) return;
        v->focused=ev->type==FocusIn;
        if(v->focused && v->cursor<0 && a->length)
            v->cursor=enabled_row251(l->hits,a->length,-1,v->top*v->columns,1);
        tile_damage251(v,v->cursor);
        return;
    }
    if(ev->type==ButtonPress || ev->type==ButtonRelease) {
        state=ev->xbutton.state;
        if(ev->xbutton.button==Button4 || ev->xbutton.button==Button5) {
            if(ev->type==ButtonPress) {
                int value,page,step,jump,upper,next;
                XmScrollBarGetValues(v->bar,&value,&page,&step,&jump);
                XtVaGetValues(v->bar,XmNmaximum,&upper,NULL);
                next=ev->xbutton.button==Button4?value-1:value+1;
                if(next>=0 && next<=upper-page)
                    XmScrollBarSetValues(v->bar,next,page,step,jump,True);
            }
            *dispatch=False;return;
        }
        if(ev->xbutton.button!=Button1) return;
        {
            Dimension width,height;
            XtVaGetValues(w,XmNwidth,&width,XmNheight,&height,NULL);
            i=ev->xbutton.x>=width || ev->xbutton.y>=height?-1:
                tile_at251(v,ev->xbutton.x,ev->xbutton.y);
        }
        if(ev->type==ButtonPress) {
            v->pressed=i;
            XmProcessTraversal(w,XmTRAVERSE_CURRENT);
            return;
        }
        if(v->pressed!=i) {v->pressed=-1;return;}
        v->pressed=-1;
        activate=(l->count&LIST_SINGLE_CLICK251) ||
            (i==v->last && ev->xbutton.time-v->when<=(Time)XtGetMultiClickTime(display));
        v->last=activate?-1:i;v->when=ev->xbutton.time;
        if(i<0) return;
    } else if(ev->type==KeyPress) {
        int next=v->cursor>=0?v->cursor:a->checked;
        state=ev->xkey.state;
        if(state&(Mod1Mask|Mod4Mask)) return;
        v->last=-1;
        switch(XLookupKeysym(&ev->xkey,0)) {
        case XK_Left:step=-1;break;
        case XK_Right:break;
        case XK_Up:step=-v->columns;break;
        case XK_Down:step=v->columns;break;
        case XK_Prior:step=-v->rows*v->columns;break;
        case XK_Next:step=v->rows*v->columns;break;
        case XK_Home:next=-1;break;
        case XK_End:next=a->length;step=-1;break;
        case XK_a:case XK_A:
            if(!(state&ControlMask) || !l->selection || l->selection->mode==NOSEL251) return;
            all=1;next=-1;break;
        case XK_space:case XK_Return:case XK_KP_Enter:
            if(next<0) return;
            activate=XLookupKeysym(&ev->xkey,0)!=XK_space || !l->selection ||
                     l->selection->mode==NOSEL251;
            if(!activate && !(state&ShiftMask)) state|=ControlMask;
            step=0;break;
        default:return;
        }
        i=step?enabled_row251(l->hits,a->length,v->cursor,next<0?0:next+step,
                              next<0 || step>0?1:-1):next;
        moveOnly=step && !all && (state&ControlMask) && !(state&ShiftMask);
    } else return;
    *dispatch=False;
    if(i<0 || i>=a->length || l->hits[i].disabled) return;
    if(v->anchor<0 && (state&ShiftMask)) v->anchor=v->cursor;
    tile_cursor251(v,i);
    if(moveOnly || (!activate && l->selection && l->selection->mode==NOSEL251)) {
        if(b->form->change)
            b->form->change(b->form->model,LIST_CURSOR_ROW251,(const char*)&i,b->index);
        return;
    }
    memset(&cb,0,sizeof(cb));cb.item_position=i+1;
    cb.reason=activate?XmCR_DEFAULT_ACTION:XmCR_BROWSE_SELECT;
    cb.event=ev;
    if(l->selection && l->selection->mode!=NOSEL251) {
        struct selection251 *s=l->selection;
        int j,lo=i,hi=i;
        if((state&ShiftMask) && v->anchor>=0 && v->anchor<a->length) {
            if(v->anchor<i) lo=v->anchor;
            else hi=v->anchor;
        } else v->anchor=i;
        positions=(int*)XtCalloc(a->length,sizeof(int));
        for(j=0;j<a->length;j++) {
            int was=s->flags && s->flags[s->visible?s->visible[j]:j];
            int take=j>=lo && j<=hi;
            if(all) take=1;
            else if(activate && s->flags && s->flags[s->visible?s->visible[i]:i]) take=was;
            else if(state&ControlMask) take=take?(!was || activate || (state&ShiftMask)):was;
            if(take && !l->hits[j].disabled) positions[cb.selected_item_count++]=j+1;
        }
        cb.selected_item_positions=positions;
        if(!activate) cb.reason=XmCR_EXTENDED_SELECT;
    }
    /* Selection may close this dialog. No access to v after dispatch. */
    form_change251(w,(XtPointer)b,(XtPointer)&cb);
    if(positions) XtFree((char*)positions);
}
static void tile_destroy251(Widget w,XtPointer data,XtPointer call) {XtFree((char*)data);}
static void tile_sync251(Widget w) {
    struct tile_view251 *v=tiles251(w);
    struct item251 *a;
    struct selection251 *s;
    if(!v || !v->binding) return;
    a=v->binding->form->items+v->binding->index;
    XtSetSensitive(XtParent(w),a->enabled);
    s=v->binding->form->layout[v->binding->index].selection;
    if(a->select_all || a->checked!=v->choice || (s && s->dirty)) {
        if(a->select_all) v->anchor=v->last=v->pressed=-1;
        if(!s || a->select_all || v->cursor>=a->length) v->cursor=a->checked;
        if(s) s->dirty=0;
        a->select_all=0;
        v->choice=a->checked;
        tile_config251(v,v->cursor);
        tile_repaint251(v);
    }
}
static Widget create_tiles251(Widget parent,struct binding251 *b) {
    struct layout251 *l=b->form->layout+b->index;
    struct item251 *a=b->form->items+b->index;
    int cols=l->count>>LIST_COLUMNS_SHIFT251;
    int size=l->vertical,rows,width,height;
    Widget box;
    struct tile_view251 *v;
    if(size<1 || (a->length && !l->hits)) return NULL;
    if(!cols) cols=4;
    rows=a->length?1+(a->length-1)/cols:1;
    width=l->width>0?l->width:cols*size;
    height=l->height>0?l->height:(rows>5?5:rows)*size;
    if(width>WidthOfScreen(XtScreen(parent))-60) width=WidthOfScreen(XtScreen(parent))-60;
    if(height>HeightOfScreen(XtScreen(parent))/2) height=HeightOfScreen(XtScreen(parent))/2;
    if(width<1 || height<1) return NULL;
    v=(struct tile_view251*)XtCalloc(1,sizeof(*v));
    v->binding=b;v->top=l->value>0?l->value/cols:0;
    v->anchor=v->pressed=v->last=-1;v->cursor=v->choice=a->checked;
    box=XtVaCreateManagedWidget("iconView",xmFormWidgetClass,parent,
        XmNmarginWidth,0,XmNmarginHeight,0,NULL);
    v->bar=XtVaCreateManagedWidget("scroll",xmScrollBarWidgetClass,box,
        XmNorientation,XmVERTICAL,XmNrightAttachment,XmATTACH_FORM,
        XmNtopAttachment,XmATTACH_FORM,XmNbottomAttachment,XmATTACH_FORM,NULL);
    v->area=XtVaCreateManagedWidget("icons",xmDrawingAreaWidgetClass,box,
        XmNuserData,v,XmNresizePolicy,XmRESIZE_NONE,XmNtraversalOn,True,
        XmNwidth,width,XmNheight,height,XmNleftAttachment,XmATTACH_FORM,
        XmNrightAttachment,XmATTACH_WIDGET,XmNrightWidget,v->bar,
        XmNtopAttachment,XmATTACH_FORM,XmNbottomAttachment,XmATTACH_FORM,NULL);
    XtAddCallback(v->bar,XmNvalueChangedCallback,tile_scroll251,(XtPointer)v);
    XtAddCallback(v->bar,XmNdragCallback,tile_scroll251,(XtPointer)v);
    XtAddCallback(v->area,XmNexposeCallback,tile_paint251,(XtPointer)v);
    XtAddCallback(v->area,XmNresizeCallback,tile_resize251,(XtPointer)v);
    XtAddCallback(box,XmNdestroyCallback,tile_destroy251,(XtPointer)v);
    XtInsertEventHandler(v->area,KeyPressMask|ButtonPressMask|ButtonReleaseMask|FocusChangeMask,
        False,tile_input251,(XtPointer)v,XtListHead);
    XtSetSensitive(box,a->enabled);
    tile_config251(v,l->value>0?-1:v->choice);
    a->select_all=0;
    return v->area;
}
