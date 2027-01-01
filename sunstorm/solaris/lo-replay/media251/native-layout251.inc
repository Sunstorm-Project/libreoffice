
#include <Xm/ScrolledW.h>
#include <Xm/PanedW.h>
#include "native-split251.inc"
#include "native-managed-view251.inc"
static int expand_row251(Widget work,int expanded) {
    Widget toggle=XtNameToWidget(XtParent(work),"expand");
    if(!toggle) return 0;
    if(!!XmToggleButtonGetState(toggle)!=!!expanded)
        XmToggleButtonSetState(toggle,expanded,False);
    if(!!XtIsManaged(work)!=!!expanded) {
        if(expanded) XtManageChild(work); else XtUnmanageChild(work);
    }
    return 1;
}
static int sensitive_row251(struct form251 *f,int i) {
    struct item251 *a=&f->items[i];
    Widget w=f->widgets[i],host=w,tab=NULL;
    int enabled=a->enabled;
    if(!w) return 0;
    switch(a->kind) {
    case SPIN251: host=XtParent(XtParent(w));break;
    case EXPAND251: case MULTILINE251: host=XtParent(w);break;
    case VIEW251:
        if(f->layout[i].value==VIEW_FILL_CANVAS251 || f->layout[i].value==VIEW_CONTENT251) break;
        host=XtParent(w);
        if(f->layout[i].value!=VIEW_MANAGED251 && f->layout[i].value!=VIEW_MANAGED_CANVAS251 &&
           !XmIsScrolledWindow(host)) host=XtParent(host);
        break;
    case PAGE251:
        XtVaGetValues(w,XmNuserData,&tab,NULL);
        if(tab) XtSetSensitive(tab,enabled);
        break;
    case COMBO251:
        if(XmIsTextField(w)) host=XtParent(w);
        else enabled=enabled && a->length>0;
        break;
    }
    if(!host) return 0;
    if(host!=w) XtSetSensitive(host,enabled);
    XtSetSensitive(w,enabled);
    return 1;
}
static Widget layout_widget251(Widget parent,struct item251 *a,struct layout251 *l,
                               struct binding251 *binding) {
    Widget w,outer;
    switch(a->kind) {
        case BOOK251:
            w=XtVaCreateManagedWidget("book",xmRowColumnWidgetClass,parent,XmNorientation,XmVERTICAL,NULL);
            outer=XtVaCreateWidget("tabs",xmRowColumnWidgetClass,w,XmNorientation,XmHORIZONTAL,
                XmNpacking,XmPACK_COLUMN,XmNnumColumns,l->count?(l->count+3)/4:1,NULL);
            if(!l->hidden) XtManageChild(outer);
            XtVaSetValues(w,XmNuserData,outer,NULL);
            break;
        case PAGE251:
            outer=NULL;
            if(!l->hidden) {
                Widget tabs=NULL;
                XtVaGetValues(parent,XmNuserData,&tabs,NULL);
                outer=XtVaCreateManagedWidget("tab",xmToggleButtonWidgetClass,tabs,
                    XmNindicatorOn,False,XmNuserData,l->value+1,NULL);
                label251(outer,a->text);
                XtInsertEventHandler(outer,KeyPressMask,False,tab_key251,(XtPointer)binding,XtListHead);
                XtAddCallback(outer,XmNvalueChangedCallback,form_change251,(XtPointer)binding);
            }
            w=XtVaCreateWidget("page",xmRowColumnWidgetClass,parent,
                XmNuserData,outer,XmNorientation,XmVERTICAL,NULL);
            break;
        case SPLIT251:
            /* Motif 1.2 only supports vertical XmPanedWindow. The
               horizontal variant uses two XmForm attachments and a sash. */
            if(l->vertical)
                w=XtVaCreateManagedWidget("split",xmPanedWindowWidgetClass,parent,NULL);
            else
                w=XtVaCreateManagedWidget("split",xmFormWidgetClass,parent,
                    XmNfractionBase,1000,XmNresizePolicy,XmRESIZE_NONE,NULL);
            break;
        case PANE251:
            w=XtVaCreateWidget("pane",xmRowColumnWidgetClass,parent,
                XmNorientation,XmVERTICAL,NULL);
            if(l->vertical) XtManageChild(w);
            if(l->value>0) XtVaSetValues(w,l->vertical?XmNheight:XmNwidth,l->value,NULL);
            break;
        case VIEW251:
            if(l->value==VIEW_MANAGED251 || l->value==VIEW_MANAGED_CANVAS251) {
                w=make_view251(parent,l,binding);
                XtSetSensitive(XtParent(w),a->enabled);
                break;
            }
            if(l->value==VIEW_FILL_CANVAS251) {
                /* An automatic scroller would keep the work area at its
                   requested minimum even as the surrounding grid grows. */
                w=XtVaCreateManagedWidget("viewport",xmFormWidgetClass,parent,
                    XmNresizePolicy,XmRESIZE_NONE,XmNshadowType,XmSHADOW_IN,
                    XmNshadowThickness,2,XmNwidth,l->width>0?l->width:320,
                    XmNheight,l->height>0?l->height:128,NULL);
                break;
            }
            outer=XtVaCreateManagedWidget("viewport",xmScrolledWindowWidgetClass,parent,
                XmNscrollingPolicy,XmAUTOMATIC,XmNscrollBarDisplayPolicy,l->value==VIEW_STATIC251?XmSTATIC:XmAS_NEEDED,
                XmNwidth,l->width>0?l->width:320,XmNheight,l->height>0?l->height:128,NULL);
            w=XtVaCreateManagedWidget("contents",xmRowColumnWidgetClass,outer,XmNorientation,XmVERTICAL,NULL);
            break;
        case EXPAND251:
            outer=XtVaCreateManagedWidget("section",xmRowColumnWidgetClass,parent,XmNorientation,XmVERTICAL,NULL);
            w=XtVaCreateManagedWidget("expand",xmToggleButtonWidgetClass,outer,XmNset,a->checked,NULL);
            label251(w,a->text);
            XtAddCallback(w,XmNvalueChangedCallback,form_change251,(XtPointer)binding);
            w=XtVaCreateWidget("contents",xmRowColumnWidgetClass,outer,XmNorientation,XmVERTICAL,NULL);
            if(a->checked) XtManageChild(w);
            break;
        default: return NULL;
    }
    XtSetSensitive(w,a->enabled);
    return w;
}
