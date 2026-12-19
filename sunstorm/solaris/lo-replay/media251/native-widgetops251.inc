#include <X11/cursorfont.h>
/* The handle belongs to this instance of the Xt tree. Never expose a
   Widget directly to the Weld adapter or keep a pointer past teardown. */
struct widget_binding251 {
    Widget w;
    struct form251 *form;
    struct widgetops251 *state;
    int frozen,busy,popup,unobscured,dropBound;
    Pixel originalBg,originalFg;
    Pixmap icon;
    struct font_binding251 *font;
    int styleBound;
    XRectangle rowMark;
    XtIntervalId artTimer,tipTimer;
    Widget tipShell;
    int watchingRows,dragButton,dragBound,dragX,dragY;
    Dimension left,right,top,bottom;
};
static struct widget_binding251 *pointer_owner251;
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
#include "native-label251.inc"
#include "native-style251.inc"
#include "native-drop251.inc"
#include "native-listops251.inc"
#include "native-celledit251.inc"
#include "native-adjust251.inc"
#include "native-row-art251.inc"
#include "native-button-icon251.inc"
#include "native-snapshot251.inc"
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
    case SCROLLDIR251: {
        unsigned char orientation;
        if(!args || !XmIsScrollBar(w)) return 0;
        XtVaGetValues(w,XmNorientation,&orientation,NULL);
        XtVaSetValues(w,XmNprocessingDirection,orientation==XmVERTICAL?
            (*args?XmMAX_ON_TOP:XmMAX_ON_BOTTOM):(*args?XmMAX_ON_LEFT:XmMAX_ON_RIGHT),NULL);
        return 1;
    }
    case SELMODE251: {
        struct form251 *f=b->form;
        int i;
        if(!XmIsList(w) || !f || !f->layout) return 0;
        for(i=0;i<f->count;i++) if(f->widgets[i]==w) {
            struct selection251 *s=(struct selection251 *)args;
            f->layout[i].selection=s;
            sync_selection251(w,s,f->items[i].length,f->items[i].checked);
            return 1;
        }
        return 0;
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
    case LISTREAD251: case LISTSCROLL251: case LISTBOX251: case LISTREDRAW251:
        return list_op251(w,operation,args);
    case READAXIS251: case WRITEAXIS251:
        if(!args || *args<0 || *args>1 || !b->state->axes) return 0;
        return adjust251(w,&b->state->axes[*args],*args,operation==WRITEAXIS251);
    case COPY251: case CUT251: case PASTE251: {
        Time timestamp=XtLastTimestampProcessed(XtDisplay(w));
        if(!XmIsTextField(w)) return 0;
        if(operation==COPY251) XmTextFieldCopy(w,timestamp);
        else if(operation==CUT251) XmTextFieldCut(w,timestamp);
        else XmTextFieldPaste(w);
        return 1;
    }
    case POPUPSHOWN251: case COMBO_WIDTH251: {
        Widget menu=NULL,combo=w;
        Dimension width=0;
        XWindowAttributes attr;
        if(XmIsTextField(w)) XtVaGetValues(w,XmNuserData,&combo,NULL);
        if(!combo) return 0;
        if(operation==COMBO_WIDTH251) {
            XtVaGetValues(XmOptionButtonGadget(combo),XmNwidth,&width,NULL);
            *args=width;return 1;
        }
        XtVaGetValues(combo,XmNsubMenuId,&menu,NULL);
        return menu && XtIsRealized(menu) && XGetWindowAttributes(display,XtWindow(menu),&attr)
            && attr.map_state==IsViewable;
    }
    case DRAGBIND251: watch_drag251(b,b->state->dragOwner!=NULL);return 1;
    case DRAGRELEASE251:
        if(pointer_owner251==b) widget_op251(b,UNGRAB251,NULL);
        XtUngrabPointer(w,CurrentTime);
        XSync(XtDisplay(w),False);return 1;
    case ATTACHDROP251: return attach_drop251(b);
    case STYLE251: return style_widget251(b);
    case ICON251:
        if(XmIsRowColumn(w)) {
            int i;
            for(i=0;i<b->form->count;i++) if(b->form->widgets[i]==w && b->form->items[i].kind==PAGE251) {
                Widget tab=NULL;
                XtVaGetValues(w,XmNuserData,&tab,NULL);
                if(!tab) return b->form->layout[i].hidden;
                return paint_icon251(tab,b->state->icon,&b->icon,1);
            }
        }
        return button_icon251(b);
    case READTEXT251: case SELECTTEXT251: case EDITCONFIG251: case WRITETEXT251:
        return edit_op251(b,operation);
    case APPLY251:
    case RESIZE251:
        apply_widget251(b);
        return 1;
    case FOCUS251:
        return XtIsRealized(w) && XmProcessTraversal(w,XmTRAVERSE_CURRENT);
    case HASFOCUS251:
    case HASCHILDFOCUS251:
        if(!XtIsRealized(w)) return 0;
        focused=XmGetFocusWidget(w);
        if(operation==HASCHILDFOCUS251)
            while(focused && focused!=w) focused=XtParent(focused);
        return focused==w;
    case GRAB251:
        if(pointer_owner251==b) return 1;
        if(pointer_owner251 || b->popup || !XtIsRealized(w)) return 0;
        if(XtGrabPointer(w,False,ButtonPressMask|ButtonReleaseMask|PointerMotionMask,
                         GrabModeAsync,GrabModeAsync,None,None,CurrentTime)!=GrabSuccess) return 0;
        pointer_owner251=b;
        return 1;
    case HASGRAB251:
        return pointer_owner251==b;
    case UNGRAB251:
        if(pointer_owner251!=b) return 0;
        pointer_owner251=NULL;
        XtUngrabPointer(w,CurrentTime);
        return 1;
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
    if(b->dragBound) watch_drag251(b,0);
    if(b->watchingRows) watch_rows251(b,0);
    if(b->dropBound) {
        b->dropBound=0;
        XtRemoveEventHandler(b->w,NoEventMask,True,drop_event251,(XtPointer)b);
        bind_drop251(p->target,0);
    }
    if(pointer_owner251==b) widget_op251(b,UNGRAB251,NULL);
    if(p->handle==b) {p->handle=NULL;p->op=NULL;p->snapshot=NULL;}
    b->state=NULL;
    b->w=NULL;
}
static void destroy_binding251(Widget w,XtPointer data,XtPointer unused) {
    struct widget_binding251 *b=(struct widget_binding251 *)data;
    release_font251(b->font);
    if(b->icon) XFreePixmap(XtDisplay(w),b->icon);
    unlink_widget251(b);
    XtFree(data);
}
static void bind_widget251(Widget w,struct widgetops251 *p,int popup,struct form251 *form) {
    struct widget_binding251 *b;
    if(!p || !w || !XtIsWidget(w)) return;
    b=(struct widget_binding251 *)XtCalloc(1,sizeof(*b));
    b->w=w;b->form=form;b->state=p;b->popup=popup;
    if(XmIsManager(w) || XmIsPrimitive(w))
        XtVaGetValues(w,XmNbackground,&b->originalBg,XmNforeground,&b->originalFg,NULL);
    p->handle=b;p->op=widget_op251;p->snapshot=snapshot251;
    XtAddEventHandler(w,VisibilityChangeMask|StructureNotifyMask,False,visibility251,(XtPointer)b);
    XtInsertEventHandler(w,KeyPressMask,False,mnemonic251,(XtPointer)b,XtListHead);
    XtAddCallback(w,XmNdestroyCallback,destroy_binding251,(XtPointer)b);
    if(XmIsTextField(w)) XtAddCallback(w,XmNmodifyVerifyCallback,mask_input251,(XtPointer)b);
    if(XmIsLabel(w)) XtVaGetValues(w,XmNmarginLeft,&b->left,XmNmarginRight,&b->right,
        XmNmarginTop,&b->top,XmNmarginBottom,&b->bottom,NULL);
    else if(XmIsText(w) || XmIsTextField(w) || XmIsRowColumn(w))
        XtVaGetValues(w,XmNmarginWidth,&b->left,XmNmarginHeight,&b->top,NULL);
    apply_widget251(b);
    if(p->dragOwner) watch_drag251(b,1);
    if(XmIsList(w) && p->art) {watch_rows251(b,1);b->watchingRows=1;}
    if((XmIsText(w) || XmIsTextField(w)) && edit_parent251(w)) {
        XtAddEventHandler(edit_parent251(w),StructureNotifyMask,False,align_resize251,(XtPointer)b);
        XtAddCallback(w,XmNvalueChangedCallback,align_changed251,(XtPointer)b);
    }
}
