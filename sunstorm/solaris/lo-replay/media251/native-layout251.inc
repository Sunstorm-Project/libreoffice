
#include <Xm/ScrolledW.h>
#include <Xm/PanedW.h>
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
                XtAddCallback(outer,XmNvalueChangedCallback,form_change251,(XtPointer)binding);
            }
            w=XtVaCreateWidget("page",xmRowColumnWidgetClass,parent,
                XmNuserData,outer,XmNorientation,XmVERTICAL,NULL);
            break;
        case SPLIT251:
            /* Solaris Motif 1.2 PanedWindow stacks children vertically.
               Pack horizontal panes side by side at their natural widths. */
            if(l->vertical)
                w=XtVaCreateManagedWidget("split",xmPanedWindowWidgetClass,parent,NULL);
            else
                w=XtVaCreateManagedWidget("split",xmRowColumnWidgetClass,parent,
                    XmNorientation,XmHORIZONTAL,XmNpacking,XmPACK_TIGHT,NULL);
            break;
        case PANE251:
            w=XtVaCreateManagedWidget("pane",xmRowColumnWidgetClass,parent,
                XmNorientation,XmVERTICAL,NULL);
            if(l->value>0) XtVaSetValues(w,l->vertical?XmNheight:XmNwidth,l->value,NULL);
            break;
        case VIEW251:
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
