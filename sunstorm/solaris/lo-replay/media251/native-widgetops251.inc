#include <X11/cursorfont.h>
/* The handle belongs to this instance of the Xt tree. Never expose a
   Widget directly to the Weld adapter or keep a pointer past teardown. */
struct widget_binding251 {
    Widget w;
    struct form251 *form;
    struct widgetops251 *state;
    int rowPlusOne,lastInsert;
    EventMask inputMask;
    XtIntervalId caretTimer,commandTimer;
    int inputFlags,lastWidth,lastHeight;
    XmTextPosition lastCaret;
    Time pressTime;
    int pressButton,pressX,pressY,pressCount;
    char *insertBuffer;
    struct managed_view251 *view,*observer;
    int frozen,busy,popup,unobscured,dropBound;
    Pixel originalBg,originalFg;
    Pixmap icon;
    struct dim_caption251 *dim;
    Widget caption;
    struct font_binding251 *font;
    int styleBound,mixed;
    XRectangle rowMark;
    XtIntervalId artTimer,tipTimer;
    Widget tipShell;
    int watchingHelp,watchingRows,dragButton,dragBound,dragX,dragY;
    Dimension left,right,top,bottom;
};
/* The binding is installed after the widget array is complete. Root
   boards have no row. Never recover a stale binding by searching a
   replacement form for a widget with the same address. */
static int bound_row251(const struct widget_binding251 *b) {
    const struct form251 *f=b->form;
    if(!f || !b->w || !f->widgets || b->rowPlusOne<=0 || b->rowPlusOne>f->count)
        return -1;
    return f->widgets[b->rowPlusOne-1]==b->w ? b->rowPlusOne-1 : -1;
}
static void skip_expose251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    if(event->type==Expose) *dispatch=False;
}
static Dimension margin251(Dimension base,int extra) {
    if(extra<=0) return base;
    return extra>32767-base?32767:(Dimension)(base+extra);
}
#include "native-text-align251.inc"
static void apply_widget251(struct widget_binding251 *b) {
    Widget w=b->w;
    struct widgetops251 *p=b->state;
    Arg args[9];
    Cardinal n=0;
    Widget host=(XmIsText(w) || XmIsTextField(w))?edit_parent251(w):NULL;
    /* An option button and an editable arrow are separate gadgets.
       Limit traversal to the requested control without disabling the
       container or making its popup choices inaccessible. */
    if(p->canFocus>=0 && b->rowPlusOne>0 &&
       b->form->items[b->rowPlusOne-1].kind==COMBO251) {
        Widget button=choice_button251(w);
        if(button) XtVaSetValues(button,XmNtraversalOn,p->canFocus!=0,NULL);
    }
    /* A non-focusable layout still contains focusable children. Motif
       traversalOn on a manager controls traversal of the entire subtree. */
    if(p->canFocus>=0 && !(XmIsForm(w) || XmIsFrame(w) || XmIsRowColumn(w) || XmIsScrolledWindow(w))) {
        XtSetArg(args[n],XmNtraversalOn,p->canFocus!=0); ++n;
    }
    if(!host && p->width>0 && p->width<=32767) { XtSetArg(args[n],XmNwidth,p->width); ++n; }
    if(!host && p->height>0 && p->height<=32767) { XtSetArg(args[n],XmNheight,p->height); ++n; }
    if(host && (p->width>0 || p->height>0)) {
        if(p->width>0 && p->width<=32767) XtVaSetValues(host,XmNwidth,p->width,NULL);
        if(p->height>0 && p->height<=32767) XtVaSetValues(host,XmNheight,p->height,NULL);
    }
    if(XmIsLabel(w)) {
        XtSetArg(args[n],XmNmarginLeft,margin251(b->left,p->start)); ++n;
        XtSetArg(args[n],XmNmarginRight,margin251(b->right,p->end)); ++n;
        XtSetArg(args[n],XmNmarginTop,margin251(b->top,p->top)); ++n;
        XtSetArg(args[n],XmNmarginBottom,margin251(b->bottom,p->bottom)); ++n;
    } else if(XmIsText(w) || XmIsTextField(w) || XmIsRowColumn(w)) {
        XtSetArg(args[n],XmNmarginWidth,margin251(b->left,p->start>p->end?p->start:p->end)); ++n;
        XtSetArg(args[n],XmNmarginHeight,margin251(b->top,p->top>p->bottom?p->top:p->bottom)); ++n;
    }
    /* Inherit allocated CDE pixels. Selection reverses the pair, without
       requesting extra cells in the shared 8-bit colormap. */
    if(p->background!=DEFAULT_BG251 && (XmIsManager(w) || XmIsPrimitive(w))) {
        Widget source=XtParent(w);
        Pixel bg,fg;
        if(p->background==TITLE_BG251 || p->background==TOOL_BG251) {
            while(source && XtParent(source) && XmIsManager(XtParent(source)))
                source=XtParent(source);
        }
        if(source && XmIsManager(source)) {
            XtVaGetValues(source,XmNbackground,&bg,XmNforeground,&fg,NULL);
        } else {
            bg=b->originalBg; fg=b->originalFg;
        }
        if(p->background==SELECTED_BG251) {
            Pixel swap=bg; bg=fg; fg=swap;
        }
        XtSetArg(args[n],XmNbackground,bg); ++n;
        XtSetArg(args[n],XmNforeground,fg); ++n;
    }
    if(n) XtSetValues(w,args,n);
    if(b->frozen!=(p->frozen!=0)) {
        b->frozen=p->frozen!=0;
        if(b->frozen)
            XtInsertEventHandler(w,ExposureMask,False,skip_expose251,NULL,XtListHead);
        else {
            XtRemoveEventHandler(w,ExposureMask,False,skip_expose251,NULL);
            if(XtIsRealized(w)) XClearArea(display,XtWindow(w),0,0,0,0,True);
        }
    }
    if(XtIsRealized(w) && b->busy!=(p->busy!=0)) {
        b->busy=p->busy!=0;
        if(b->busy) {
            Cursor cursor=XCreateFontCursor(display,XC_watch);
            XDefineCursor(display,XtWindow(w),cursor);
            XFreeCursor(display,cursor);
        } else XUndefineCursor(display,XtWindow(w));
        XFlush(display);
    }
}
#include "native-local-window251.inc"
#include "native-edit251.inc"
#include "native-clipboard251.inc"
#include "native-input251.inc"
#include "native-label251.inc"
#include "native-style251.inc"
#include "native-drop251.inc"
#include "native-listops251.inc"
#include "native-celledit251.inc"
#include "native-adjust251.inc"

/* XmText and XmAUTOMATIC own their geometry. Only observe their bars.
   Never borrow a bar belonging to the surrounding dialog viewport. */
static int observe_scroll251(struct widget_binding251 *b,struct binding251 *binding,int text) {
    struct managed_view251 *observer;
    Widget child=binding->scrollChild;
    Widget host=XtParent(child?child:b->w);
    int axis,icons=child && XmIsDrawingArea(child);
    if(!icons && !text && host && !XmIsScrolledWindow(host)) host=XtParent(host);
    if(!host || (!icons && !XmIsScrolledWindow(host))) return 0;
    observer=(struct managed_view251*)XtCalloc(1,sizeof(*observer));
    b->observer=observer;
    observer->binding=binding;
    observer->outer=host;
    observer->work=child;
    for(axis=(text || icons)?1:0;axis<2;++axis) {
        Widget bar=NULL;
        if(icons) bar=tiles251(child)->bar;
        else XtVaGetValues(host,axis?XmNverticalScrollBar:XmNhorizontalScrollBar,&bar,NULL);
        if(!bar && child && !axis) continue;
        if(!bar) return 0;
        observer->bar[axis]=bar;
        XtVaGetValues(bar,XmNvalue,&observer->last[axis],NULL);
        XtAddCallback(bar,XmNvalueChangedCallback,view_scrolled251,(XtPointer)observer);
        XtAddCallback(bar,XmNdragCallback,view_scrolled251,(XtPointer)observer);
    }
    return 1;
}
static void stop_observing251(struct widget_binding251 *b) {
    int axis;
    struct managed_view251 *observer=b->observer;
    observer->binding=NULL;
    for(axis=0;axis<2;++axis) {
        Widget bar=observer->bar[axis];
        if(!bar) continue;
        XtRemoveCallback(bar,XmNvalueChangedCallback,view_scrolled251,(XtPointer)observer);
        XtRemoveCallback(bar,XmNdragCallback,view_scrolled251,(XtPointer)observer);
    }
    b->observer=NULL;
    XtFree((char*)observer);
}
#include "native-row-art251.inc"
#include "native-mixed251.inc"
#include "native-button-icon251.inc"
#include "native-snapshot251.inc"
/* Controllers often change a whole toolbar from a single status update.
   Synchronous callbacks flush before returning. Coalesce updates arriving
   from elsewhere until the next Xt dispatch. */
static int refresh_pane251(struct form251 *f,int i) {
    struct item251 *a=f->items+i;
    Widget pane=f->widgets[i];
    if(!a->select_all) return 1;
    if(!pane || !refresh_commands251(pane,f->layout[i].commands,a->length)) return 0;
    a->select_all=0;
    return 1;
}
static void redraw_commands251(XtPointer data,XtIntervalId *id) {
    struct widget_binding251 *b=(struct widget_binding251*)data;
    struct form251 *f=b->form;
    int i=b->rowPlusOne-1,status;
    if(!b->state || b->commandTimer!=*id) return;
    b->commandTimer=0;
    if(!attached_form251(f) || f->result!=-2 || !f->change) return;
    status=f->change(f->model,COMMAND_ROW251,NULL,i);
    if(!attached_form251(f) || f->result!=-2 || status==INPUT_IDLE251) return;
    if(status==REMOUNT251) {f->result=REMOUNT251;return;}
    if(status!=1) f->result=-1;
    else if(f->items[i].kind==LIST251 || f->items[i].kind==COMBO251)
        sync_rows251(f,i,i+1);
    else if(!refresh_pane251(f,i)) f->result=-1;
}
static int widget_op251(void *handle,int operation,int *args) {
    struct widget_binding251 *b=(struct widget_binding251 *)handle;
    Widget w,focused;
    if(!b || !b->state || !b->w) return 0;
    w=b->w;
    switch(operation) {
    case EDITCELL251: case ENDCELL251: return edit_cell251(b,operation,args);
    case ACCESSCOLORS251: {
        XColor colors[2];
        Colormap map;
        int i;
        if(!args) return 0;
        XtVaGetValues(w,XmNforeground,&colors[0].pixel,XmNbackground,&colors[1].pixel,XmNcolormap,&map,NULL);
        if(!XQueryColors(display,map,colors,2)) return 0;
        for(i=0;i<2;i++) args[i]=((colors[i].red>>8)<<16)|((colors[i].green>>8)<<8)|(colors[i].blue>>8);
        return 1;
    }
    case ATTACHLOCAL251: return attach_local251(b);
    case ALIGNFIELD251: return align_field251(b);
    case MASK251: return edit_op251(b,operation);
    case LASTINSERT251: return b->lastInsert;
    case SCROLLDIR251: {
        unsigned char orientation;
        if(!args || !XmIsScrollBar(w)) return 0;
        XtVaGetValues(w,XmNorientation,&orientation,NULL);
        XtVaSetValues(w,XmNprocessingDirection,orientation==XmVERTICAL?
            (*args?XmMAX_ON_TOP:XmMAX_ON_BOTTOM):(*args?XmMAX_ON_LEFT:XmMAX_ON_RIGHT),NULL);
        return 1;
    }
    case COMMANDUPDATE251:
        if(!b->rowPlusOne || !b->form || !b->form->change) return 0;
        if(!b->commandTimer)
            b->commandTimer=XtAppAddTimeOut(ctx,0,redraw_commands251,(XtPointer)b);
        return 1;
    case CONTROLVALUE251: {
        int i=b->rowPlusOne-1;
        struct controlvalue251 *value=(struct controlvalue251*)args;
        struct item251 *a;
        Widget target=w;
        if(!args || !b->form || i<0 || i>=b->form->count) return 0;
        a=&b->form->items[i];
        switch(a->kind) {
        case RANGE251: case SCROLL251:
            range_resources251(w,a);
            return 1;
        case CALENDAR251:
            update_calendar251(w,a);
            return 1;
        case METER251: case BUSY251:
            if(value->state!=a->checked) {
                a->checked=value->state;
                if(a->kind==METER251) XmScaleSetValue(w,a->checked);
                else busy_state251(w,a->checked);
            }
            return 1;
        case RADIO251: case CHECK251: case TOGGLE251:
            if(a->kind==CHECK251) mixed_state251(b,value->state==2);
            a->checked=value->state;
            if(!!XmToggleButtonGetState(w)!=(a->checked==1))
                XmToggleButtonSetState(w,a->checked==1,False);
            break;
        case EXPAND251:
            target=XtNameToWidget(XtParent(w),"expand");
            if(!target) return 0;
            break;
        case GROUPBOX251:
            target=XtNameToWidget(w,"caption");
            if(!target || !value->caption) return 0;
            a->text=value->caption;
            if(!*a->text) {XtUnmanageChild(target);return 1;}
            if(!XtIsManaged(target)) XtManageChild(target);
            break;
        case LABEL251: case PUSH251: case ACTION251: case MENU251: case LINK251:
            break;
        default:return 0;
        }
        if(!value->caption) return 1;
        a->text=value->caption;
        if(b->state->style && b->state->style->wrap)
            wrap_label251(target,a->text,b->state->width);
        else if(label251(target,a->text) && b->state->icon && !button_icon251(b)) return 0;
        return form_caption251(b->form,i);
    }
    case LISTEN251:
        if(!b->form || !b->form->layout) return 0;
        listen_form251(b->form);
        return 1;
    case TOOLTIP251:
        watch_help_control251(b,!b->watchingRows && b->state->tip);
        return 1;
    case FORMRELAYOUT251:
        if(!b->form) return 0;
        if(b->form->result==-2) b->form->result=REMOUNT251;
        return 1;
    case FORMVISIBLE251: {
        Widget shell=w;
        while(shell && !XtIsShell(shell)) shell=XtParent(shell);
        return args && map_session251(shell,*args);
    }
    case SENSITIVE251: {
        int index=b->rowPlusOne-1;
        if(!args) return 0;
        if(index<0) {XtSetSensitive(w,*args);return 1;}
        if(!b->form || index>=b->form->count) return 0;
        b->form->items[index].enabled=!!*args;
        return sensitive_row251(b->form,index) && form_caption251(b->form,index);
    }
    case EXPANDED251: {
        int index=b->rowPlusOne-1;
        if(!args || !b->form || index<0 || index>=b->form->count ||
           b->form->items[index].kind!=EXPAND251) return 0;
        b->form->items[index].checked=!!*args;
        return expand_row251(w,*args);
    }
    case SHELLTITLE251: {
        const struct tablabel251 *label=(const struct tablabel251*)args;
        Widget shell=w;
        while(shell && !XtIsShell(shell)) shell=XtParent(shell);
        if(!shell || !label || !label->text) return 0;
        XtVaSetValues(shell,XtNtitle,label->text,XtNiconName,label->text,NULL);
        return 1;
    }
    case BOOKSELECT251: {
        struct form251 *form=b->form;
        int i=bound_row251(b);
        if(i<0 || !form->layout || form->items[i].kind!=BOOK251 || !args ||
           *args<0 || *args>=form->layout[i].count) return 0;
        form->layout[i].value=*args;
        show_page251(form,i);
        return 1;
    }
    case TABLABEL251: {
        struct tablabel251 *label=(struct tablabel251*)args;
        Widget tab=NULL;
        if(!label || !label->text || !XmIsRowColumn(w)) return 0;
        XtVaGetValues(w,XmNuserData,&tab,NULL);
        if(!tab) return 0;
        if(label251(tab,label->text) && b->state->icon)
            return paint_icon251(tab,b->state->icon,&b->icon,1);
        return 1;
    }
    case READSPLIT251: case WRITESPLIT251:
        return split_op251(w,operation,args);
    case SELMODE251: {
        struct form251 *f=b->form;
        int i=bound_row251(b);
        struct selection251 *s=(struct selection251 *)args;
        if(i<0 || !XmIsList(w) || !f->layout) return 0;
        f->layout[i].selection=s;
        sync_selection251(w,s,f->items[i].length,f->items[i].checked);
        return 1;
    }
    case ROWAT251: return row_at251(b,args);
    case ANCHOR251: {
        Dimension width,height;
        Widget anchor=w;
        if(!args || !XtIsRealized(w)) return 0;
        if(*args>=0) {
            WidgetList kids;
            Cardinal count,i;
            if(!XmIsRowColumn(w)) return 0;
            XtVaGetValues(w,XmNchildren,&kids,XmNnumChildren,&count,NULL);
            for(i=0;i<count;i++) {
                int id=0;
                XtVaGetValues(kids[i],XmNuserData,&id,NULL);
                if(id==*args+1 && XtIsManaged(kids[i])) {anchor=kids[i];break;}
            }
            if(i==count || !XtIsWidget(anchor) || !XtIsRealized(anchor)) return 0;
        }
        XtVaGetValues(anchor,XmNwidth,&width,XmNheight,&height,NULL);
        args[0]=(int)XtWindow(anchor);args[1]=width;args[2]=height;
        return 1;
    }
    case TOOLMOD251: {
        Window root,child;
        int rx,ry,x,y;
        unsigned mask;
        if(!args || !XtIsRealized(w) || !XQueryPointer(display,XtWindow(w),&root,&child,&rx,&ry,&x,&y,&mask)) return 0;
        *args=(int)mask;return 1;
    }
    case TOOLDROP251: {
        WidgetList kids;
        Cardinal count,i;
        unsigned char orientation;
        Dimension barWidth,barHeight;
        if(!args || !XmIsRowColumn(w)) return 0;
        XtVaGetValues(w,XmNchildren,&kids,XmNnumChildren,&count,XmNorientation,&orientation,
            XmNwidth,&barWidth,XmNheight,&barHeight,NULL);
        if(args[0]<0 || args[0]>=barWidth || args[1]<0 || args[1]>=barHeight) {*args=-1;return 1;}
        for(i=0;i<count;i++) {
            Position x,y;
            Dimension width,height;
            int index=0;
            if(!XtIsManaged(kids[i])) continue;
            XtVaGetValues(kids[i],XmNx,&x,XmNy,&y,XmNwidth,&width,XmNheight,&height,XmNuserData,&index,NULL);
            if(orientation==XmVERTICAL ? args[1]<y+height/2 : args[0]<x+width/2) {
                *args=index-1;return 1;
            }
        }
        *args=(int)count;return 1;
    }
    case LISTCURSOR251: case LISTREAD251: case LISTSCROLL251: case LISTBOX251: case LISTREDRAW251:
        return list_op251(w,operation,args);
    case VIEWPOLICY251: {
        if(!args) return 0;
        if(b->view) {
            b->view->policies=*args;
            manage_axis251(b->view,0);
            manage_axis251(b->view,1);
        } else {
            Widget host;
            int axis;
            if(!b->observer) return 0;
            host=b->observer->outer;
            if(!b->observer->work)
                XtVaSetValues(host,XmNscrollBarDisplayPolicy,
                    ((*args&3)==AXIS_SHOW251 || ((*args>>2)&3)==AXIS_SHOW251)?XmSTATIC:XmAS_NEEDED,NULL);
            for(axis=0;axis<2;++axis) {
                Widget bar=b->observer->bar[axis];
                int policy=(*args>>(axis*2))&3;
                if(!bar) {
                    if(policy==AXIS_SHOW251) return 0;
                    continue;
                }
                XtSetMappedWhenManaged(bar,policy!=AXIS_HIDE251);
            }
        }
        return 1;
    }
    case READAXIS251: case WRITEAXIS251:
        if(!args || *args<0 || *args>1 || !b->state->axes) return 0;
        if(b->observer) {
            w=b->observer->bar[*args];
            if(!w) {
                struct adjustment251 *a=&b->state->axes[*args];
                if(operation==WRITEAXIS251 && (a->mask&31) && (a->value || a->upper>a->page))
                    return 0;
                a->mask=0;
                return 1;
            }
        }
        return adjust251(w,&b->state->axes[*args],*args,operation==WRITEAXIS251,b->view);
    case COPY251: case CUT251: case PASTE251:
        return text_clipboard251(b,operation,XtLastTimestampProcessed(XtDisplay(w)));
    case POPUPSHOWN251:
        return b->form && b->form->bindings && b->rowPlusOne>0 &&
            b->rowPlusOne<=b->form->count && b->form->bindings[b->rowPlusOne-1].comboPosted;
    case COMBO_WIDTH251: {
        Widget combo=w;
        Dimension width=0;
        if(XmIsTextField(w)) XtVaGetValues(w,XmNuserData,&combo,NULL);
        if(!combo || !args) return 0;
        XtVaGetValues(XmIsTextField(w)?combo:XmOptionButtonGadget(combo),XmNwidth,&width,NULL);
        *args=width;return 1;
    }
    case DRAGBIND251: watch_drag251(b,b->state->dragOwner!=NULL);return 1;
    case DRAGRELEASE251:
        if(pointer_owner251 && pointer_owner251!=w) return 0;
        if(pointer_owner251) capture_pointer251(w,0,UNGRAB251);
        else XtUngrabPointer(w,CurrentTime);
        XSync(XtDisplay(w),False);return 1;
    case ATTACHDROP251: return attach_drop251(b);
    case STYLE251: return style_widget251(b) && refresh_caption251(b,1);
    case ICON251:
        if(XmIsRowColumn(w)) {
            int i=bound_row251(b);
            if(b->rowPlusOne && i<0) return 0;
            if(i>=0 && b->form->items[i].kind==PAGE251) {
                Widget tab=NULL;
                XtVaGetValues(w,XmNuserData,&tab,NULL);
                if(!tab) return b->form->layout[i].hidden;
                return paint_icon251(tab,b->state->icon,&b->icon,1);
            }
        }
        release_caption251(b,1);
        return button_icon251(b) && refresh_caption251(b,1);
    case READTEXT251: case SELECTTEXT251: case EDITCONFIG251: case WRITETEXT251:
        return edit_op251(b,operation);
    case APPLY251:
    case RESIZE251:
        apply_widget251(b);
        return refresh_caption251(b,1);
    case FOCUS251:
        return XtIsRealized(w) && XmProcessTraversal(w,XmTRAVERSE_CURRENT);
    case HASFOCUS251:
    case HASCHILDFOCUS251:
        if(!XtIsRealized(w)) return 0;
        focused=XmGetFocusWidget(w);
        if(focus_member251(b->form,b->rowPlusOne-1,focused)) return 1;
        if(operation==HASCHILDFOCUS251)
            while(focused && focused!=w) focused=XtParent(focused);
        return focused==w;
    case GRAB251: case HASGRAB251: case UNGRAB251:
        return capture_pointer251(w,b->popup,operation);
    case VISIBLEGEOMETRY251:
    case GEOMETRY251: {
        Position x=0,y=0;
        Dimension width=0,height=0;
        XtWidgetGeometry preferred;
        if(!args) return 0;
        if(operation==VISIBLEGEOMETRY251) {
            XWindowAttributes attr;
            if(!XtIsRealized(w) || !XGetWindowAttributes(display,XtWindow(w),&attr) ||
               attr.map_state!=IsViewable) return 0;
        }
        memset(&preferred,0,sizeof(preferred));
        XtVaGetValues(w,XmNwidth,&width,XmNheight,&height,NULL);
        XtQueryGeometry(w,NULL,&preferred);
        if(XtIsRealized(w)) XtTranslateCoords(w,0,0,&x,&y);
        args[0]=x;args[1]=y;args[2]=width;args[3]=height;
        args[4]=(preferred.request_mode&CWWidth)?preferred.width:width;
        args[5]=(preferred.request_mode&CWHeight)?preferred.height:height;
        return 1;
    }
    case ATTENTION251:
        XBell(display,0);
        XFlush(display);
        return 1;
    default: return 0;
    }
}
static void unlink_widget251(struct widget_binding251 *b) {
    struct widgetops251 *p=b->state;
    if(!p) return;
    {struct localwindow251 *item;for(item=p->local;item;item=item->next) detach_local251(item);}
    if((XmIsText(b->w) || XmIsTextField(b->w)) && edit_parent251(b->w))
        XtRemoveEventHandler(edit_parent251(b->w),StructureNotifyMask,False,align_resize251,(XtPointer)b);
    if(b->commandTimer) {XtRemoveTimeOut(b->commandTimer);b->commandTimer=0;}
    if(b->inputFlags) listen_widget251(b,0);
    if(XmIsText(b->w) || XmIsTextField(b->w))
        XtRemoveEventHandler(b->w,KeyPressMask,False,clipboard_input251,(XtPointer)b);
    if(b->watchingHelp) watch_help_control251(b,0);
    if(b->observer) stop_observing251(b);
    if(b->view) {b->view->binding=NULL;b->view=NULL;}
    if(b->dragBound) watch_drag251(b,0);
    if(b->mixed) mixed_state251(b,0);
    if(b->watchingRows==2) {
        hide_row_tip251(b);
        XtRemoveEventHandler(b->w,PointerMotionMask|LeaveWindowMask|ButtonPressMask|KeyPressMask,
            False,row_input251,(XtPointer)b);
    } else if(b->watchingRows) watch_rows251(b,0);
    if(b->dropBound) {
        b->dropBound=0;
        XtRemoveEventHandler(b->w,NoEventMask,True,drop_event251,(XtPointer)b);
        bind_drop251(p->target,0);
    }
    if(pointer_owner251==b->w) capture_pointer251(b->w,0,UNGRAB251);
    if(p->handle==b) {p->handle=NULL;p->op=NULL;p->snapshot=NULL;}
    b->state=NULL;
    b->w=NULL;
}
static void destroy_binding251(Widget w,XtPointer data,XtPointer unused) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    if(b->insertBuffer) XtFree(b->insertBuffer);
    release_caption251(b,0);
    release_font251(b->font);
    if(b->icon) XFreePixmap(XtDisplay(w),b->icon);
    unlink_widget251(b);
    XtFree(data);
}
static void bind_widget251(Widget w,struct widgetops251 *p,int popup,struct form251 *form,int row) {
    struct widget_binding251 *b;
    if(!p || !w || !XtIsWidget(w)) return;
    b=(struct widget_binding251 *)XtCalloc(1,sizeof(*b));
    b->w=w;b->form=form;b->state=p;b->popup=popup;b->rowPlusOne=row+1;
    if(XmIsManager(w) || XmIsPrimitive(w))
        XtVaGetValues(w,XmNbackground,&b->originalBg,XmNforeground,&b->originalFg,NULL);
    p->handle=b;p->op=widget_op251;p->snapshot=snapshot251;
    XtAddEventHandler(w,VisibilityChangeMask|StructureNotifyMask,False,visibility251,(XtPointer)b);
    XtInsertEventHandler(w,KeyPressMask,False,mnemonic251,(XtPointer)b,XtListHead);
    XtAddCallback(w,XmNdestroyCallback,destroy_binding251,(XtPointer)b);
    if(XmIsTextField(w)) XtAddCallback(w,XmNmodifyVerifyCallback,mask_input251,(XtPointer)b);
    if(XmIsText(w) || XmIsTextField(w))
        XtAddEventHandler(w,KeyPressMask,False,clipboard_input251,(XtPointer)b);
    if(XmIsLabel(w)) XtVaGetValues(w,XmNmarginLeft,&b->left,XmNmarginRight,&b->right,
        XmNmarginTop,&b->top,XmNmarginBottom,&b->bottom,NULL);
    else if(XmIsText(w) || XmIsTextField(w) || XmIsRowColumn(w))
        XtVaGetValues(w,XmNmarginWidth,&b->left,XmNmarginHeight,&b->top,NULL);
    apply_widget251(b);
    if(p->dragOwner) watch_drag251(b,1);
    if(XmIsList(w) && p->art) {watch_rows251(b,1);b->watchingRows=1;}
    if(XmIsDrawingArea(w) && p->art && form && form->layout) {
        int i=bound_row251(b);
        if(i>=0 && form->items[i].kind==LIST251 && (form->layout[i].count&LIST_ICONS251)) {
            b->watchingRows=2;
            XtAddEventHandler(w,PointerMotionMask|LeaveWindowMask|ButtonPressMask|KeyPressMask,
                False,row_input251,(XtPointer)b);
        }
    }
    if(!b->watchingRows && p->tip) watch_help_control251(b,1);
    if((XmIsText(w) || XmIsTextField(w)) && edit_parent251(w)) {
        XtAddEventHandler(edit_parent251(w),StructureNotifyMask,False,align_resize251,(XtPointer)b);
        XtAddCallback(w,XmNvalueChangedCallback,align_changed251,(XtPointer)b);
    }
}
