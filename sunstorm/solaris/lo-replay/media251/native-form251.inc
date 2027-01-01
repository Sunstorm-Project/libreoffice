#include <Xm/Frame.h>
#include "form251.h"
#include <Xm/Label.h>
#include <Xm/Separator.h>
#include <Xm/MessageB.h>
#include <Xm/Scale.h>
#include <Xm/ScrollBar.h>
int sst251_range_v1(void) { return 1; }
static void range_resources251(Widget w,struct item251 *a) {
    const struct range251 *r=(const struct range251 *)a->text;
    if (a->kind==SCROLL251)
        XtVaSetValues(w,XmNprocessingDirection,r->vertical?
            (r->reverse?XmMAX_ON_TOP:XmMAX_ON_BOTTOM):(r->reverse?XmMAX_ON_LEFT:XmMAX_ON_RIGHT),
            XmNminimum,r->lower,XmNmaximum,r->upper,XmNsliderSize,r->size,
                      XmNincrement,r->step,XmNpageIncrement,r->page,XmNvalue,r->value,NULL);
    else
        XtVaSetValues(w,XmNprocessingDirection,r->vertical?
            (r->reverse?XmMAX_ON_TOP:XmMAX_ON_BOTTOM):(r->reverse?XmMAX_ON_LEFT:XmMAX_ON_RIGHT),
            XmNminimum,r->lower,XmNmaximum,r->upper,XmNscaleMultiple,r->page>r->upper-r->lower?r->upper-r->lower:r->page,
                      XmNvalue,r->value,NULL);
}
#include <Xm/Text.h>
int sst251_multiline_v1(void) { return 1; }
int sst251_meter_toggle_v1(void) { return 1; }
#include <Xm/ArrowB.h>
#include <X11/keysym.h>
/* Older v2 plugins interpret unknown controls as push buttons. */
int sst251_spin_v1(void) { return 1; }
#include <Xm/ToggleB.h>
#include <Xm/List.h>
struct form251 {
    struct item251 *items;
    int count, result, updating;
    Widget *widgets;
    change251 change;
    void *model;
    struct layout251 *layout;
    struct binding251 *bindings;
    struct form251 *older;
    struct widgetops251 *rootOps;
};
struct binding251 { struct form251 *form; int index; Widget editor; int edit_action,edit_column; const char *edit_value; Widget scrollChild; int comboPosted; };

static int label251(Widget w,const char *text) {
    char *copy=XtNewString(text),*p=copy;
    KeySym mnemonic=NoSymbol;
    XmString label;
    while (*text) {
        if (*text=='~' && text[1]) {
            text++;
            if (*text!='~') mnemonic=(unsigned char)*text;
        }
        *p++=*text++;
    }
    *p=0;
    label=XmStringCreateLtoR(copy,XmFONTLIST_DEFAULT_TAG);
    XtFree(copy);
    {
        XmString previous=NULL;
        KeySym key=NoSymbol;
        int same;
        XtVaGetValues(w,XmNlabelString,&previous,XmNmnemonic,&key,NULL);
        same=previous && key==mnemonic && XmStringCompare(previous,label);
        if(previous) XmStringFree(previous);
        if(!same) XtVaSetValues(w,XmNlabelString,label,XmNmnemonic,mnemonic,NULL);
        XmStringFree(label);
        return !same;
    }
}

#include "native-busy251.inc"
static struct form251 *live_form251;
static struct form251 *find_model251(void *model) {
    struct form251 *p;
    for(p=live_form251;p;p=p->older) if(p->model==model) return p;
    return NULL;
}
static int attached_form251(const struct form251 *form) {
    const struct form251 *p;
    for(p=live_form251;p;p=p->older) if(p==form) return 1;
    return 0;
}
void sst251_indicator_v1(void *model,int index,int value) {
    struct form251 *f=find_model251(model);
    if (!f || index<0 || index>=f->count) return;
    if (f->items[index].kind==METER251) XmScaleSetValue(f->widgets[index],value);
    if (f->items[index].kind==BUSY251) busy_state251(f->widgets[index],value);
}
static void form_change251(Widget,XtPointer,XtPointer);
#include "native-scale251.inc"
#include "native-calendar251.inc"
#include "native-canvas251.inc"
#include "native-icon-grid251.inc"
#include "native-command251.inc"
#include "native-select251.inc"
#include "native-tree251.inc"
#include "native-columns251.inc"
#include "native-layout251.inc"
static int map_session251(Widget,int);
static void sync_rows251(struct form251 *,int,int);
/* Weld identifies a choice by its entry or option manager. Xt can
   instead report the sibling arrow or the option button gadget. Do
   not count unrelated children of a shared container as this row. */
static Widget choice_button251(Widget w) {
    Widget arrow=NULL;
    if(!XmIsTextField(w)) return XmOptionButtonGadget(w);
    XtVaGetValues(w,XmNuserData,&arrow,NULL);
    return arrow;
}
static int focus_member251(const struct form251 *f,int i,Widget focus) {
    Widget w;
    if(!focus || !f || i<0 || i>=f->count || !(w=f->widgets[i])) return 0;
    if(w==focus) return 1;
    if(f->items[i].kind!=COMBO251) return 0;
    if(XtParent(focus)!=(XmIsTextField(w)?XtParent(w):w)) return 0;
    return choice_button251(w)==focus;
}
#include "native-widgetops251.inc"
static int restore_cursor251(struct form251 *f,int i) {
    int pos;
    if(!f->change || !f->layout || !f->layout[i].ops || !f->items[i].length) return 1;
    pos=f->change(f->model,LIST_CURSOR_ROW251,NULL,i);
    if(!pos) return 1;
    if(pos<0 || pos>f->items[i].length) return 0;
    --pos;
    return list_op251(f->widgets[i],LISTCURSOR251,&pos);
}
static void sync_change251(struct form251 *,int,int);
static void entry_key251(Widget field,XtPointer data,XEvent *ev,Boolean *dispatch) {
    struct binding251 *b=(struct binding251 *)data;
    struct form251 *f=b->form;
    KeySym sym;
    int ok,async=attached_form251(f);
    (void)field;
    if(ev->type!=KeyPress || (ev->xkey.state&(ShiftMask|ControlMask|Mod1Mask))) return;
    sym=XLookupKeysym(&ev->xkey,0);
    if(sym!=XK_Return && sym!=XK_KP_Enter) return;
    *dispatch=False;
    if(f->updating || f->result!=-2) return;
    ok=f->change(f->model,b->index,NULL,ENTRY_ACTIVATE251);
    sync_change251(f,async,ok);
    if(async && !attached_form251(f)) return;
    if(ok==ENTRY_DEFAULT251 && f->result==-2) *dispatch=1;
}
static void form_change251(Widget w,XtPointer data,XtPointer event) {
    struct binding251 *b=(struct binding251 *)data;
    struct form251 *f=b->form;
    int i=b->index,ok,async=attached_form251(f);
    if (f->updating || f->result!=-2) return;
    if(f->items[i].kind==LIST251 && b->edit_value) {
        struct celledit251 e={b->edit_action,b->edit_column,b->edit_value};
        b->edit_value=NULL;
        ok=f->change(f->model,i,(const char *)&e,-3);
    } else if(f->items[i].kind==LIST251 && w!=f->widgets[i]) {
        int col=0;
        XtVaGetValues(w,XmNuserData,&col,NULL);
        ok=f->change(f->model,i,"H",col);
    } else if (f->items[i].kind==SPIN251 && w!=f->widgets[i]) {
        unsigned char dir;
        XtVaGetValues(w,XmNarrowDirection,&dir,NULL);
        ok=f->change(f->model,i,NULL,dir==XmARROW_UP?1:-1);
    } else if (f->items[i].kind==SPIN251 && !event) {
        ok=f->change(f->model,i,NULL,0);
    } else if (f->items[i].kind==RANGE251 || f->items[i].kind==SCROLL251) {
        int v;
        XtVaGetValues(w,XmNvalue,&v,NULL);
        if(f->items[i].kind==SCROLL251 && event) {
            int reason=((XmScrollBarCallbackStruct *)event)->reason;
            char code[2]={0,0};
            switch(reason) {
                case XmCR_DECREMENT:code[0]='1';break;
                case XmCR_INCREMENT:code[0]='2';break;
                case XmCR_PAGE_DECREMENT:code[0]='3';break;
                case XmCR_PAGE_INCREMENT:code[0]='4';break;
                case XmCR_DRAG: case XmCR_VALUE_CHANGED:code[0]='5';break;
            }
            ok=f->change(f->model,i,code,v);
        } else ok=f->change(f->model,i,NULL,v);
    } else if (f->items[i].kind==TOOLS251) {
        int value=0;
        XtVaGetValues(w,XmNuserData,&value,NULL);
        ok=f->change(f->model,i,NULL,value-1);
    } else if (f->items[i].kind==MENU251 || f->items[i].kind==LINK251 || f->items[i].kind==PUSH251 || f->items[i].kind==ACTION251) {
        ok=f->change(f->model,i,NULL,0);
    } else if (f->items[i].kind==COMBO251 && XmIsTextField(w)) {
        char *text=XmTextFieldGetString(w);
        if(!text) {f->result=-1;return;}
        ok=f->change(f->model,i,text,-1);
        XtFree(text);
    } else if (f->items[i].kind==COMBO251) {
        int pick=0;
        XtVaGetValues(w,XmNuserData,&pick,NULL);
        ok=f->change(f->model,i,NULL,pick-1);
    } else if (f->items[i].kind==BOOK251) {
        int page=0;
        XtVaGetValues(w,XmNuserData,&page,NULL);
        ok=f->change(f->model,i,NULL,page-1);
    } else if (f->items[i].kind==CALENDAR251) {
        int cell=0;
        XtVaGetValues(w,XmNuserData,&cell,NULL);
        if(cell<=42 && event && ((XmPushButtonCallbackStruct *)event)->click_count>1) cell+=CAL_ACCEPT251;
        ok=f->change(f->model,i,NULL,cell);
    } else if (f->items[i].kind==MULTILINE251) {
        char *value=XmTextGetString(w);
        if (!value) {f->result=-1;return;}
        ok=f->change(f->model,i,value,0);
        XtFree(value);
    } else if (f->items[i].kind==FIELD251 || f->items[i].kind==SPIN251) {
        char *s=XmTextFieldGetString(w);
        if(!s) {f->result=-1;return;}
        ok=f->change(f->model,i,s,0);
        XtFree(s);
    } else if (f->items[i].kind==LIST251) {
        XmListCallbackStruct *e=(XmListCallbackStruct *)event;
        if (!e || e->item_position<1 || e->item_position>f->items[i].length) {
            f->result=-1;
            return;
        }
        {
            char action[2]={0,0};
            struct celltoggle251 cell={'T',-1};
            if(e->reason<=-6 && e->reason>=-32772)
                cell.column=-e->reason-6;
            if(e->reason==-5) action[0]='M';
            else if(e->reason==XmCR_DEFAULT_ACTION) action[0]='5';
            else if(e->reason>=0 && f->layout && !f->layout[i].selection &&
                    e->event && e->event->type==ButtonRelease &&
                    e->event->xbutton.button==Button1)
                action[0]=(f->layout[i].count&LIST_SINGLE_CLICK251)?'S':'P';
            if(e->reason<0 && e->reason>=-4) action[0]='0'-e->reason;
            if(cell.column<0 && f->layout && f->layout[i].selection &&
               (!action[0] || (f->layout[i].count&LIST_ICONS251))) {
                struct selection251 *sel=f->layout[i].selection;
                sel->dirty=1;
                sel->count=(e->reason==XmCR_EXTENDED_SELECT || (f->layout[i].count&LIST_ICONS251))?
                    e->selected_item_count:0;
                sel->positions=sel->count?e->selected_item_positions:NULL;
            }
            ok=f->change(f->model,i,cell.column>=0?(const char *)&cell:action[0]?action:NULL,
                         e->item_position-1);
        }
    } else ok=f->change(f->model,i,NULL,XmToggleButtonGetState(w));
    sync_change251(f,async,ok);
}
static void sync_change251(struct form251 *f,int async,int ok) {
    if (async && !attached_form251(f)) return;
    if (f->result!=-2) return;
    if (ok==REMOUNT251) { f->result=REMOUNT251; return; }
    if (ok<0) return;
    if (!ok) { f->result=-1; return; }
    sync_rows251(f,0,f->count);
}
/* Mounted Weld setters publish plain captions synchronously through
   CONTROLVALUE251. No text snapshot is needed. Keep the row protocol
   for unbound controls, wrapping changes and icon composition. */
static int direct_value251(const struct widgetops251 *ops) {
    return ops && ops->handle && ops->op;
}
static int direct_caption251(const struct widgetops251 *ops,int kind) {
    if(!direct_value251(ops) || ops->style || ops->icon) return 0;
    switch(kind) {
        case GROUPBOX251: case LABEL251: case CHECK251: case RADIO251:
        case TOGGLE251: case ACTION251: case LINK251: case PUSH251: case MENU251:
            return 1;
        default: return 0;
    }
}
static void sync_rows251(struct form251 *f,int first,int end) {
    int i;
    for (i=first;i<end;i++) {
        struct item251 *a=f->items+i;
        struct widgetops251 *ops=f->layout?f->layout[i].ops:NULL;
        if(a->kind==TOOLHOST251) continue; /* managed by the toolbar */
        if(a->kind==GROUPBOX251 && f->layout && f->layout[i].frame==1
           && !direct_caption251(ops,a->kind)) {
            Widget title=XtNameToWidget(f->widgets[i],"caption");
            if(title && a->text && *a->text) {label251(title,a->text);XtManageChild(title);}
            else if(title) XtUnmanageChild(title);
        }
        if(a->kind==GROUPBOX251 || a->kind==GRID251 || a->kind==SEPARATOR251) {
            XtSetSensitive(f->widgets[i],a->enabled);
            continue;
        }
        if(a->kind==MESSAGE251) continue;
        /* Native editing already changed the widget. Programmatic edits
           and formatting use WRITETEXT251, including outside this loop. */
        if(a->kind==FIELD251 || a->kind==SPIN251 || a->kind==MULTILINE251) continue;
        if (a->kind==RANGE251 || a->kind==SCROLL251) {
            XtSetSensitive(f->widgets[i],a->enabled);
            /* Mouse and scale key events read the installed native value.
               Programmatic changes, including changes by the handler,
               arrive through CONTROLVALUE251 once the range is valid. */
            if(!direct_value251(ops)) range_resources251(f->widgets[i],a);
            continue;
        }
        if (a->kind==TOOLS251) {
            if(!refresh_pane251(f,i)) {f->result=-1;return;}
            continue;
        }
        if (a->kind==CANVAS251) {
            XtSetSensitive(f->widgets[i],a->enabled);
            continue;
        }
        if (a->kind==COMBO251) {
            const struct combo251 *state=(const struct combo251 *)a->text;
            f->updating=1;
            XtSetSensitive(f->widgets[i],a->enabled && (state->entry || a->length>0));
            if(state->entry && (a->select_all&COMBO_TEXT251)) {
                a->select_all&=~COMBO_TEXT251;
                XmTextFieldSetString(f->widgets[i],(char *)state->entry);
                if(ops && ops->edit && ops->edit->positioned) {
                    if(!ops->op || !ops->op(ops->handle,SELECTTEXT251,NULL)) {
                        f->updating=0;f->result=-1;return;
                    }
                } else XmTextFieldSetInsertionPosition(f->widgets[i],XmTextFieldGetLastPosition(f->widgets[i]));
            }
            if(a->select_all&COMBO_ROWS251) {
                a->select_all&=~COMBO_ROWS251;
                combo_rows251(f->widgets[i],a,&f->bindings[i]);
            }
            f->updating=0;
            if(!form_caption251(f,i)) {f->result=-1;return;}
            continue;
        }
        if (a->kind>=BOOK251 && a->kind<=EXPAND251) {
            if(a->kind==BOOK251)
                show_page251(f,i);
            if(a->kind==EXPAND251 && !expand_row251(f->widgets[i],a->checked)) {
                f->result=-1;return;
            }
            continue;
        }
        if (a->kind==CALENDAR251) {
            XtSetSensitive(f->widgets[i],a->enabled);
            update_calendar251(f->widgets[i],a);
            continue;
        }
        if (a->kind==BUSY251) {
            if(!direct_value251(ops)) busy_state251(f->widgets[i],a->checked);
            continue;
        }
        if (a->kind==METER251) {
            if(!direct_value251(ops)) XmScaleSetValue(f->widgets[i],a->checked);
            continue;
        }
        XtSetSensitive(f->widgets[i],a->enabled);
        if (a->kind==TOGGLE251 || a->kind==CHECK251 || a->kind==RADIO251) {
            if(a->kind==CHECK251 && f->layout && f->layout[i].ops)
                mixed_state251(f->layout[i].ops->handle,a->checked==2);
            if(!!XmToggleButtonGetState(f->widgets[i])!=(a->checked==1))
                XmToggleButtonSetState(f->widgets[i],a->checked==1,False);
        }
        if (a->kind==LIST251) {
            int rebuilt=a->select_all;
            if(f->layout && (f->layout[i].count&LIST_ICONS251)) {
                tile_sync251(f->widgets[i]);
                if(rebuilt && !restore_cursor251(f,i)) {f->result=-1;return;}
                continue;
            }
            if(f->layout && a->select_all) {
                if(!fill_rows251(f->widgets[i],f->layout+i,a,f->bindings+i,1)) {f->result=-1;return;}
                a->select_all=0;
            }
            sync_selection251(f->widgets[i],f->layout?f->layout[i].selection:NULL,a->length,a->checked);
            if(rebuilt && !restore_cursor251(f,i)) {f->result=-1;return;}
            if(f->layout && f->layout[i].ops && f->layout[i].ops->art) {
                struct widget_binding251 *binding=f->layout[i].ops->handle;
                if(binding && !binding->watchingRows) {watch_rows251(binding,1);binding->watchingRows=1;}
                queue_rows251(binding);
            }
        } else if (a->kind!=FIELD251 && a->kind!=MULTILINE251) {
            if(!direct_caption251(ops,a->kind)) {
                if(ops && ops->style && ops->style->wrap) wrap_label251(f->widgets[i],a->text,ops->width);
                else if(label251(f->widgets[i],a->text) && ops && ops->icon && ops->handle
                        && !button_icon251(ops->handle)) {f->result=-1;return;}
            }
            /* Sensitivity can change through an ancestor independently
               of the caption. Keep the 8-bit disabled image in sync. */
            if(!form_caption251(f,i)) {f->result=-1;return;}
        }
    }
}

static void spin_commit251(Widget field,XtPointer data,XtPointer unused) {
    form_change251(field,data,NULL);
}
static int spin_step251(KeySym sym) {
    switch(sym) {
    case XK_Up: return 1;
    case XK_Down: return -1;
    case XK_Prior: return 2;
    case XK_Next: return -2;
    default: return 0;
    }
}
static void spin_key251(Widget field,XtPointer data,XEvent *ev,Boolean *dispatch) {
    struct binding251 *b=(struct binding251*)data;
    struct form251 *f=b->form;
    int step,status;
    if(!*dispatch || !attached_form251(f) || f->updating || f->result!=-2 ||
       !XtIsSensitive(field)) return;
    if(ev->type==KeyPress) {
        KeySym sym;
        if(ev->xkey.state&(ShiftMask|ControlMask|Mod1Mask|Mod4Mask)) return;
        sym=XLookupKeysym(&ev->xkey,0);
        if(sym==XK_Return || sym==XK_KP_Enter) {
            entry_key251(field,data,ev,dispatch);
            return;
        }
        step=spin_step251(sym);
    } else if(ev->type==ButtonPress && !(ev->xbutton.state&(ShiftMask|ControlMask|Mod1Mask|Mod4Mask))) {
        step=ev->xbutton.button==Button4?1:ev->xbutton.button==Button5?-1:0;
    } else return;
    if(!step) return;
    *dispatch=False;
    status=f->change(f->model,b->index,NULL,step);
    sync_change251(f,1,status);
}

struct form_session251 {
    /* First member, so the live form chain also identifies each session. */
    struct form251 f;
    struct choice251 *choices;
    struct binding251 *binds;
    Widget shell,board;
    struct widgetops251 *popupOps;
    int popup,grabbed,hidden,embedded;
    Widget cancelButton;
    int clientWidth,clientHeight;
    int remount,requestedWidth,requestedHeight;
    struct collapsed251 *collapsed;
    Window parent;
    struct window251 *window;
    finish251 finish;
};
static void link_session251(struct form_session251 *next) {
    if(next->embedded) {
        /* A panel is never a dialog owner. Insert below all current
           sessions, preserving nested modal and popup grab order. */
        struct form251 **link=&live_form251;
        while(*link) link=&(*link)->older;
        *link=&next->f;
    } else {
        next->f.older=live_form251;
        live_form251=&next->f;
    }
}
static struct form_session251 *top_session251(void) {
    return (struct form_session251*)live_form251;
}
#include "native-popover251.inc"
static void restore_grabs251(struct form251 *,struct form251 *);
/* XtRemoveGrab removes newer grabs as well. Preserve the order when an
   older modeless window is hidden, shown or turned into a modal one. */
static void modal_grab251(struct form_session251 *s,int want) {
    struct form251 *p;
    Widget first=NULL;
    if(s->grabbed==!!want) return;
    if(!want) XtRemoveGrab(s->shell);
    else {
        for(p=live_form251;p && p!=&s->f;p=p->older) {
            struct form_session251 *newer=(struct form_session251*)p;
            if(newer->grabbed) first=newer->shell;
        }
        if(first) XtRemoveGrab(first);
        else if(pending_prompt251) XtRemoveGrab(pending_prompt251->shell);
        XtAddGrab(s->shell,True,False);
    }
    s->grabbed=!!want;
    restore_grabs251(live_form251,&s->f);
    if(pending_prompt251) XtAddGrab(pending_prompt251->shell,True,False);
}
static int map_session251(Widget shell,int show) {
    struct form251 *p;
    if(!shell || !XtIsRealized(shell)) return 0;
    for(p=live_form251;p;p=p->older) {
        struct form_session251 *s=(struct form_session251*)p;
        if(s->shell!=shell) continue;
        if(s->popup && !show) {
            /* The popup also owns keyboard and pointer grabs. Its
               normal dismissal path releases both before destruction. */
            p->result=DISMISS251;
            return 1;
        }
        s->hidden=!show;
        modal_grab251(s,show && !s->collapsed && (!s->window || s->window->modal));
        if(show) XtMapWidget(shell); else XtUnmapWidget(shell);
        return 1;
    }
    return 0;
}
#include "native-collapse251.inc"
static int remember_form251(struct form251 *);
#include "native-window251.inc"
#include "native-sizes251.inc"
#include "native-grid251.inc"
/* A remount retires every Xt child. Save only the current editor and
   the adjustments whose ranges belong to the application controller.
   No pointer to an old Xt widget survives the reconstruction. */
static int remember_form251(struct form251 *f) {
    Widget focus;
    int i,selected=-1;
    /* Inline panels bind their real first child instead of a dialog root. */
    if(!f->layout || (!f->rootOps && !((struct form_session251*)f)->embedded)) return 1;
    ((struct form_session251*)f)->remount=1;
    focus=XmGetFocusWidget(((struct form_session251*)f)->shell);
    for(i=0;i<f->count;i++) {
        struct widgetops251 *ops=f->layout[i].ops;
        struct widget_binding251 *binding;
        int axis;
        if(!ops || !ops->handle) continue;
        binding=(struct widget_binding251*)ops->handle;
        if(focus_member251(f,i,focus) && f->items[i].enabled && ops->canFocus!=0)
            selected=i;
        if(f->items[i].kind==LIST251 && f->items[i].length>0) {
            int pos[2]={0,0};
            if(!ops->op || !ops->op(ops->handle,LISTREAD251,pos)) return 0;
            if(pos[0]>=0 && (!f->change ||
               f->change(f->model,REMEMBER_LIST251,(const char*)pos,i)!=1)) return 0;
        }
        if(!ops->axes || (!binding->view && !binding->observer)) continue;
        for(axis=0;axis<2;axis++) {
            if(binding->observer && !binding->observer->bar[axis]) continue;
            if(!ops->op || !ops->op(ops->handle,READAXIS251,&axis)) return 0;
            ops->axes[axis].mask|=binding->view?31:1;
        }
    }
    if(selected>=0) {
        struct widgetops251 *ops=f->layout[selected].ops;
        for(i=0;i<f->count;i++) if(f->layout[i].ops)
            f->layout[i].ops->inputFlags&=~INITIAL251;
        ops->inputFlags|=INITIAL251;
        /* An editable choice's arrow owns no text. Read its paired entry. */
        Widget editor=f->widgets[selected];
        if(XmIsText(editor) || XmIsTextField(editor)) {
            if(!f->change || f->change(f->model,REMEMBER_FIELD251,NULL,selected)!=1 ||
               !ops->edit || !ops->op || !ops->op(ops->handle,READTEXT251,NULL)) return 0;
            ops->edit->positioned=1;
        }
    }
    return 1;
}
static void drain_form251(void) {
    struct form251 *f;
    if(pending_prompt251) {drain_prompt251();return;}
    for(f=live_form251;f;f=f->older) {
        struct form_session251 *s=(struct form_session251*)f;
        /* Synchronous dialogs own their result and bound the nested loop. */
        if(!s->finish) return;
        if(f->result!=-2) {
            int answer=f->result;
            if(answer==REMOUNT251 && !remember_form251(f)) {
                fprintf(stderr,"weld251 failed to preserve dialog input state\n");
                answer=-1;
            }
            f->result=-2;
            s->finish(f->model,answer);
            return; /* Dispatch can destroy any number of sessions. */
        }
        if(s->grabbed) return;
    }
}
static void free_session251(struct form_session251 *s) {
    free_collapsed251(s->collapsed);
    free(s->f.widgets);
    free(s->choices);
    free(s->binds);
    free(s);
}
/* Xt may defer phase-two destruction until the current event unwinds.
   The shell owns the bindings until all child destroy callbacks have run. */
static void release_form251(Widget shell,XtPointer data,XtPointer unused) {
    free_session251((struct form_session251 *)data);
}
/* A fixed notebook is measured anew for the incoming page. WREAD251
   writes both the old frame origin and its actual dimensions. Replaying
   those as requests clips tall pages and pins narrow ones to the old
   frame. Keep explicit requests, including single-axis requests, and
   let the original placement policy position the new shell. */
static int retire_geometry251(struct form_session251 *s) {
    struct window251 *v=s->window;
    if(s->embedded) return 1;
    if(s->remount && !v->resizable) {
        v->width=s->requestedWidth;
        v->height=s->requestedHeight;
        return 1;
    }
    if(!invoke_window251(s,WREAD251)) return 0;
    if(s->collapsed) {v->width=s->collapsed->width;v->height=s->collapsed->height;}
    return 1;
}
static void retire_form251(struct form_session251 *s) {
    int i;
    s->f.updating=1;
    for(i=0;i<s->f.count;i++)
        if(s->f.widgets[i] && s->f.items[i].kind==CANVAS251)
            detach_canvas251(s->f.widgets[i]);
        else if(s->f.widgets[i] && s->f.layout && s->f.items[i].kind==LIST251 &&
                (s->f.layout[i].count&LIST_ICONS251))
            tiles251(s->f.widgets[i])->binding=NULL;
    if(s->f.layout) for(i=0;i<s->f.count;i++) {
        struct widgetops251 *ops=s->f.layout[i].ops;
        if(ops && ops->handle) {
            struct widget_binding251 *b=(struct widget_binding251 *)ops->handle;
            if(b->w==s->f.widgets[i]) unlink_widget251(b);
        }
    }
    if(s->popupOps && s->popupOps->handle)
        unlink_widget251((struct widget_binding251 *)s->popupOps->handle);
    if(s->window && s->window->session==s) {
        struct window251 *v=s->window;
        if(!retire_geometry251(s))
            fprintf(stderr,"weld251 cannot read native dialog frame before destruction\n");
        if(v->ops && v->ops->handle) unlink_widget251((struct widget_binding251 *)v->ops->handle);
        v->session=NULL;v->invoke=NULL;v->xid=0;v->display=NULL;v->visual=NULL;
        s->window=NULL;
    }
    if(s->embedded && XtIsRealized(s->shell)) {
        /* The document and Xt use different Display connections. Detach
           before the editor is allowed to destroy the clipping window. */
        XUnmapWindow(display,XtWindow(s->shell));
        XReparentWindow(display,XtWindow(s->shell),DefaultRootWindow(display),0,0);
        XSync(display,False);
    }
    XtDestroyWidget(s->shell);
}
static void close_form251(struct form_session251 *s) {
    s->f.updating=1;
    if(s->popup) {
        XtUngrabPointer(s->shell,CurrentTime);
        XtUngrabKeyboard(s->shell,CurrentTime);
    }
    if(s->grabbed) XtRemoveGrab(s->shell);
    retire_form251(s);
    XFlush(display);
}
/* XtRemoveGrab removes all grabs above the requested shell too.
   Re-establish surviving modal grabs from oldest to newest. */
static void restore_grabs251(struct form251 *f,struct form251 *stop) {
    struct form_session251 *s;
    if(!f || f==stop) return;
    restore_grabs251(f->older,stop);
    s=(struct form_session251*)f;
    if(s->grabbed) XtAddGrab(s->shell,True,False);
}
static void unlink_form251(struct form_session251 *s) {
    struct form251 **link=&live_form251;
    struct form251 *older=s->f.older;
    int grabbed=s->grabbed;
    while(*link && *link!=&s->f) link=&(*link)->older;
    if(!*link) return;
    *link=older;
    s->f.older=NULL;
    close_form251(s);
    if(grabbed) {
        restore_grabs251(live_form251,older);
        if(pending_prompt251) XtAddGrab(pending_prompt251->shell,True,False);
    }
}
static void drop_form251(void *ptr) {
    struct form_session251 *s=(struct form_session251*)find_model251(ptr);
    struct form_session251 *top=top_session251();
    if(!s || !s->finish) return;
    if(!s->embedded && top!=s && top && top->popup && top->f.older==&s->f)
        top->f.result=-1;
    unlink_form251(s);
}
static struct form_session251 *reject_form251(struct form_session251 *s,const char *stage,int row) {
    int kind=row>=0 && row<s->f.count?s->f.items[row].kind:-1;
    fprintf(stderr,"weld251 native form stage=%s row=%d kind=%d\n",stage,row,kind);
    retire_form251(s);
    return NULL;
}
/* XmNhelpCallback is invoked by the desktop's virtual Help binding.
   Both it and the normal Help action preserve the open dialog. */
static void dialog_help251(Widget w,XtPointer data,XtPointer call) {
    struct form_session251 *s=(struct form_session251*)data;
    struct form251 *f=&s->f;
    Widget focus;
    int row=-1,i,status;
    if(!attached_form251(f) || !f->change || f->updating || f->result!=-2) return;
    focus=XmGetFocusWidget(s->shell);
    while(focus && focus!=s->shell && row<0) {
        for(i=0;i<f->count;i++) if(focus_member251(f,i,focus)) {row=i;break;}
        focus=XtParent(focus);
    }
    status=f->change(f->model,HELP_ROW251,NULL,row);
    sync_change251(f,1,status);
}
static void dismiss_dialog251(Widget w,XtPointer data,XtPointer call) {
    struct form_session251 *s=(struct form_session251*)data;
    Widget cancel=s->cancelButton;
    if(s->f.updating || s->f.result!=-2) return;
    if(!cancel) s->f.result=DISMISS251;
    else if(XtIsSensitive(cancel)) XtCallCallbacks(cancel,XmNactivateCallback,NULL);
}
static void dialog_escape251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    if(event->type==KeyPress && !(event->xkey.state&(ShiftMask|ControlMask|Mod1Mask)) &&
       XLookupKeysym(&event->xkey,0)==XK_Escape) {
        *dispatch=False;
        dismiss_dialog251(w,data,NULL);
    }
}
static struct form_session251 *make_form251(unsigned long parent,const char *title,
        struct item251 *items,int fields,int count,int def,int cancel,change251 change,void *model,struct layout251 *layout) {
    struct form_session251 *s;
    struct form251 *f;
    struct choice251 *choices;
    struct binding251 *binds;
    Widget shell,board,column,root,buttons,focus=NULL,viewport=NULL;
    Dimension width,height;
    int i,sw,sh;
    int popup=layout && cancel==-1 && fields==count && count>0;
    int embedded=cancel==INLINE_PANEL251;
    if(embedded && (!parent || !layout || fields!=count || count<1 ||
        !layout[0].window || layout[0].window->modal || !native_register())) return NULL;
    if(!display || !ctx || fields<0 || fields>count || def>=count || count<1) return NULL;
    if(!embedded && !popup && cancel!=NO_CANCEL_BUTTON251 &&
       (cancel<0 || cancel>=count || (cancel<fields && items[cancel].kind!=PUSH251))) return NULL;
    if(cancel==NO_CANCEL_BUTTON251 && (!layout || !layout[0].window)) return NULL;
    if(layout && !pack_boxes251(layout,items,fields)) return NULL;
    s=calloc(1,sizeof(*s));
    if (!s) return NULL;
    s->f.widgets=calloc(count,sizeof(*s->f.widgets));
    s->choices=calloc(count,sizeof(*s->choices));
    s->binds=calloc(count,sizeof(*s->binds));
    if (!s->f.widgets || !s->choices || !s->binds) {
        free_session251(s);
        return NULL;
    }
    f=&s->f; f->layout=layout; choices=s->choices; binds=s->binds;
    f->bindings=binds; f->items=items; f->count=count; f->change=change; f->model=model; f->result=-2;
    /* Popups can host the same input-method clients as ordinary dialogs. */
    s->embedded=embedded;
    shell=XtVaAppCreateShell(embedded?"editorPanel":"dialog","Office",topLevelShellWidgetClass,display,
        XtNoverrideRedirect,(popup || embedded)?True:False,
        XtNtitle,*title?title:"LibreOffice",XmNdeleteResponse,XmDO_NOTHING,
        XtNmappedWhenManaged,False,NULL);
    s->shell=shell;
    if(!popup && !embedded && parent) inherit_desktop251(shell,parent);
    XtAddCallback(shell,XmNdestroyCallback,release_form251,(XtPointer)s);
    sw=WidthOfScreen(XtScreen(shell)); sh=HeightOfScreen(XtScreen(shell));
    /* Leave prompts and override-redirect popups alone. Keep the action
       row outside the scroll area, including when changing book pages. */
    if(embedded) board=XtVaCreateWidget("panel",xmFormWidgetClass,shell,
        XmNmarginWidth,0,XmNmarginHeight,0,NULL);
    else if(layout && !popup && fields && items[0].kind!=MESSAGE251) {
        board=XtVaCreateWidget("dialog",xmFormWidgetClass,shell,NULL);
        viewport=XtVaCreateWidget("fields",xmScrolledWindowWidgetClass,board,
            XmNscrollingPolicy,XmAUTOMATIC,XmNscrollBarDisplayPolicy,XmAS_NEEDED,
            XmNshadowThickness,0,XmNtopAttachment,XmATTACH_FORM,
            XmNleftAttachment,XmATTACH_FORM,XmNrightAttachment,XmATTACH_FORM,NULL);
    } else board=XtVaCreateWidget("dialog",xmBulletinBoardWidgetClass,shell,NULL);
    /* A panel has one real root. Attach the outer Xt child (including
       wrappers around text fields, lists and menus) directly to the form. */
    column=embedded?board:XtVaCreateManagedWidget("content",xmRowColumnWidgetClass,viewport?viewport:board,
        XmNorientation,XmVERTICAL,XmNspacing,8,NULL);
    root=column; buttons=NULL;
    for (i=0;i<count;i++) {
        struct item251 *a=items+i;
        Widget w;
        column=root;
        if(layout && i<fields && layout[i].parent>=0) {
            int parent_index=layout[i].parent;
            if(parent_index>=i) { return reject_form251(s,"parent order",i); }
            column=f->widgets[parent_index];
            if(XmIsFrame(column) && layout[i].frame!=2) {
                column=XtNameToWidget(column,"work");
                if(!column) {return reject_form251(s,"frame work area",i);}
            }
        }
        binds[i].form=f; binds[i].index=i;
        if(a->kind==TOOLHOST251) {
            if(!layout || i>=fields || layout[i].parent<0 || items[layout[i].parent].kind!=TOOLS251 ||
               !(f->widgets[i]=tool_host251(column,layout[i].value))) {
                return reject_form251(s,"tool host",i);
            }
            continue;
        }
        if(a->kind==SEPARATOR251) {
            Arg sep[2];
            if(!layout) {return reject_form251(s,"separator layout",i);}
            XtSetArg(sep[0],XmNorientation,layout[i].vertical?XmVERTICAL:XmHORIZONTAL);
            XtSetArg(sep[1],XmNtraversalOn,False);
            w=XmCreateSeparator(column,"separator",sep,2);
            if(!w) {return reject_form251(s,"separator widget",i);}
            XtManageChild(w);
            f->widgets[i]=w;
            XtSetSensitive(w,a->enabled);
            continue;
        }
        if(a->kind==GRID251 || (a->kind==GROUPBOX251 && (layout[i].hidden&FLEX_BOX251))) {
            f->widgets[i]=XtVaCreateManagedWidget("grid",xmFormWidgetClass,column,
                XmNresizePolicy,XmRESIZE_ANY,XmNfractionBase,GRID_BASE251,NULL);
            XtSetSensitive(f->widgets[i],a->enabled);
            continue;
        }
        if(a->kind==GROUPBOX251 && layout[i].frame) {
            Widget frame=XtVaCreateManagedWidget("frame",xmFrameWidgetClass,column,NULL);
            f->widgets[i]=frame;
            XtVaCreateManagedWidget("work",xmRowColumnWidgetClass,frame,
                XmNchildType,XmFRAME_WORKAREA_CHILD,XmNorientation,XmVERTICAL,NULL);
            if(layout[i].frame==1) {
                Widget title=XtVaCreateWidget("caption",xmLabelWidgetClass,frame,
                    XmNchildType,XmFRAME_TITLE_CHILD,NULL);
                if(a->text && *a->text) {label251(title,a->text);XtManageChild(title);}
            }
            XtSetSensitive(f->widgets[i],a->enabled);
            continue;
        }
        if(a->kind==GROUPBOX251) {
            f->widgets[i]=XtVaCreateManagedWidget("group",xmRowColumnWidgetClass,column,
                XmNorientation,layout[i].vertical?XmVERTICAL:XmHORIZONTAL,NULL);
            if(layout[i].count>0)
                XtVaSetValues(f->widgets[i],XmNspacing,layout[i].count-1,NULL);
            XtSetSensitive(f->widgets[i],a->enabled);
            continue;
        }
        if(a->kind==MESSAGE251) {
            XmString text=XmStringCreateLtoR((char *)a->text,XmFONTLIST_DEFAULT_TAG);
            if(a->length<0) {
                w=XtVaCreateManagedWidget("detail",xmLabelWidgetClass,column,
                    XmNlabelString,text,XmNalignment,XmALIGNMENT_BEGINNING,NULL);
            } else {
                int type=a->length==1?XmDIALOG_WARNING:a->length==2?XmDIALOG_QUESTION:
                         a->length==3?XmDIALOG_ERROR:a->length==4?XmDIALOG_INFORMATION:XmDIALOG_MESSAGE;
                w=XtVaCreateWidget("message",xmMessageBoxWidgetClass,column,
                    XmNdialogType,type,XmNmessageString,text,XmNautoUnmanage,False,NULL);
                XtUnmanageChild(XmMessageBoxGetChild(w,XmDIALOG_OK_BUTTON));
                XtUnmanageChild(XmMessageBoxGetChild(w,XmDIALOG_CANCEL_BUTTON));
                XtUnmanageChild(XmMessageBoxGetChild(w,XmDIALOG_HELP_BUTTON));
                XtManageChild(w);
            }
            XmStringFree(text);
            f->widgets[i]=w;
            continue;
        }
        if(a->kind==TOOLS251) {
            Widget pane;
            pane=w=XtVaCreateManagedWidget("tools",xmRowColumnWidgetClass,column,
                XmNorientation,layout[i].vertical?XmVERTICAL:XmHORIZONTAL,NULL);
            if(!build_commands251(pane,layout[i].commands,a->length,form_change251,(XtPointer)&binds[i])) {
                return reject_form251(s,"commands",i);
            }
            f->widgets[i]=w;
            XtSetSensitive(w,a->enabled);
            continue;
        }
        if(a->kind==CANVAS251) {
            w=make_canvas251(column,(struct canvas251 *)a->text);
            if(layout && i<fields && layout[i].parent>=0 &&
               items[layout[i].parent].kind==VIEW251 &&
               (layout[layout[i].parent].value==VIEW_FILL_CANVAS251 ||
                layout[layout[i].parent].value==VIEW_MANAGED_CANVAS251)) {
                const struct layout251 *l=layout+layout[i].parent;
                if(l->value==VIEW_MANAGED_CANVAS251) {
                    struct managed_view251 *v=managed_view251(column);
                    const struct canvas251 *c=(const struct canvas251 *)a->text;
                    /* Preserve the viewport minimum for fixed previews.
                       Their initial drawing allocation is only a hint. */
                    int fixed=l->count==(AXIS_HIDE251|(AXIS_HIDE251<<2));
                    XtVaSetValues(v->outer,
                        XmNwidth,l->width>0?l->width:fixed && c->width<316?320:c->width+4,
                        XmNheight,l->height>0?l->height:fixed && c->height<124?128:c->height+4,NULL);
                    XtInsertEventHandler(w,ButtonPressMask,False,view_wheel251,(XtPointer)v,XtListHead);
                }
                XtVaSetValues(w,XmNtopAttachment,XmATTACH_FORM,XmNbottomAttachment,XmATTACH_FORM,
                    XmNleftAttachment,XmATTACH_FORM,XmNrightAttachment,XmATTACH_FORM,
                    XmNtopOffset,2,XmNbottomOffset,2,XmNleftOffset,2,XmNrightOffset,2,NULL);
            }
            f->widgets[i]=w;
            XtSetSensitive(w,a->enabled);
            continue;
        }
        if(a->kind==MENU251 || a->kind==LINK251 || a->kind==PUSH251) {
            w=XtVaCreateManagedWidget(a->kind==MENU251?"menuButton":a->kind==PUSH251?"button":"link",xmPushButtonWidgetClass,column,NULL);
            XtAddCallback(w,XmNactivateCallback,form_change251,(XtPointer)&binds[i]);
            f->widgets[i]=w;
            XtSetSensitive(w,a->enabled);
            label251(w,a->text);
            continue;
        }
        if(a->kind==COMBO251) {
            w=create_combo251(column,a,&binds[i]);
            if(XmIsTextField(w)) {
                XtInsertEventHandler(w,KeyPressMask,False,entry_key251,(XtPointer)&binds[i],XtListHead);
                if(!focus && a->enabled) focus=w;
            }
            a->select_all=0;
            f->widgets[i]=w;
            continue;
        }
        if(layout && a->kind>=BOOK251 && a->kind<=EXPAND251) {
            /* A scrolled list, icon grid or text area creates its own
               host below. Use the insertion parent only until then. */
            if(a->kind==VIEW251 && layout[i].value==VIEW_CONTENT251) {
                f->widgets[i]=column;
                continue;
            }
            f->widgets[i]=layout_widget251(column,a,&layout[i],&binds[a->kind==PAGE251?layout[i].parent:i]);
            if(!f->widgets[i]) return reject_form251(s,"layout control",i);
            continue;
        }
        if (i==fields) buttons=XtVaCreateManagedWidget("actions",xmRowColumnWidgetClass,viewport?board:column,
            XmNorientation,XmHORIZONTAL,XmNpacking,XmPACK_COLUMN,XmNnumColumns,1,
            XmNentryAlignment,XmALIGNMENT_CENTER,XmNspacing,8,NULL);
        if (a->kind==RANGE251 || a->kind==SCROLL251) {
            const struct range251 *r=(const struct range251 *)a->text;
            w=XtVaCreateManagedWidget("range",a->kind==SCROLL251?xmScrollBarWidgetClass:xmScaleWidgetClass,
                column,XmNorientation,r->vertical?XmVERTICAL:XmHORIZONTAL,
                XmNprocessingDirection,r->vertical?(r->reverse?XmMAX_ON_TOP:XmMAX_ON_BOTTOM):
                                                    (r->reverse?XmMAX_ON_LEFT:XmMAX_ON_RIGHT),NULL);
            range_resources251(w,a);
            XtAddCallback(w,XmNvalueChangedCallback,form_change251,(XtPointer)&binds[i]);
            XtAddCallback(w,XmNdragCallback,form_change251,(XtPointer)&binds[i]);
            if(a->kind==SCROLL251) {
                XtAddCallback(w,XmNincrementCallback,form_change251,(XtPointer)&binds[i]);
                XtAddCallback(w,XmNdecrementCallback,form_change251,(XtPointer)&binds[i]);
                XtAddCallback(w,XmNpageIncrementCallback,form_change251,(XtPointer)&binds[i]);
                XtAddCallback(w,XmNpageDecrementCallback,form_change251,(XtPointer)&binds[i]);
            } else bind_scale251(w,&binds[i]);
            f->widgets[i]=w;
            XtSetSensitive(w,a->enabled);
            continue;
        } else if (a->kind==MULTILINE251) {
            Arg args[7];
            int wrap=layout && layout[i].value;
            XtSetArg(args[0],XmNeditMode,XmMULTI_LINE_EDIT);
            XtSetArg(args[1],XmNrows,5);
            XtSetArg(args[2],XmNcolumns,layout && layout[i].ops && layout[i].ops->edit?
                layout[i].ops->edit->columns:36);
            XtSetArg(args[3],XmNvalue,a->text);
            XtSetArg(args[4],XmNeditable,!a->checked);
            XtSetArg(args[5],XmNwordWrap,wrap?True:False);
            XtSetArg(args[6],XmNscrollHorizontal,wrap?False:True);
            w=XmCreateScrolledText(edit_host251(column),"text",args,7);
            if (a->length>0) XmTextSetMaxLength(w,a->length);
            XtManageChild(w);
            place_field251(w);
            if (!focus && a->enabled) focus=w;
            XtAddCallback(w,XmNvalueChangedCallback,form_change251,(XtPointer)&binds[i]);
        } else if (a->kind==FIELD251 || a->kind==SPIN251) {
            Widget row=column;
            if (a->kind==SPIN251)
                row=XtVaCreateManagedWidget("spin",xmRowColumnWidgetClass,column,
                    XmNorientation,XmHORIZONTAL,XmNspacing,2,XmNmarginHeight,0,NULL);
            w=XtVaCreateManagedWidget("entry",xmTextFieldWidgetClass,edit_host251(row),
                XmNcolumns,layout && layout[i].ops && layout[i].ops->edit?
                    layout[i].ops->edit->columns:(a->kind==SPIN251?16:36),XmNvalue,a->text,NULL);
            place_field251(w);
            if (a->kind==SPIN251) {
                Widget up=XtVaCreateManagedWidget("up",xmArrowButtonWidgetClass,row,
                    XmNarrowDirection,XmARROW_UP,XmNtraversalOn,False,NULL);
                Widget down=XtVaCreateManagedWidget("down",xmArrowButtonWidgetClass,row,
                    XmNarrowDirection,XmARROW_DOWN,XmNtraversalOn,False,NULL);
                XtAddCallback(up,XmNactivateCallback,form_change251,(XtPointer)&binds[i]);
                XtAddCallback(down,XmNactivateCallback,form_change251,(XtPointer)&binds[i]);
                XtAddCallback(w,XmNlosingFocusCallback,spin_commit251,(XtPointer)&binds[i]);
                XtInsertEventHandler(w,KeyPressMask|ButtonPressMask,False,spin_key251,(XtPointer)&binds[i],XtListHead);
            } else XtInsertEventHandler(w,KeyPressMask,False,entry_key251,(XtPointer)&binds[i],XtListHead);
            if (a->length>0) XmTextFieldSetMaxLength(w,a->length);
            if (!focus && a->enabled) focus=w;
            XtAddCallback(w,XmNvalueChangedCallback,form_change251,(XtPointer)&binds[i]);
        } else if (a->kind==TOGGLE251 || a->kind==CHECK251 || a->kind==RADIO251) {
            w=XtVaCreateManagedWidget(a->kind==RADIO251?"radio":"check",xmToggleButtonWidgetClass,column,
                XmNindicatorOn,a->kind!=TOGGLE251,XmNindicatorType,a->kind==RADIO251?XmONE_OF_MANY:XmN_OF_MANY,
                XmNset,a->checked==1,XmNalignment,XmALIGNMENT_BEGINNING,NULL);
            XtAddCallback(w,XmNvalueChangedCallback,form_change251,(XtPointer)&binds[i]);
        } else if(a->kind==LIST251 && layout && (layout[i].count&LIST_ICONS251)) {
            w=create_tiles251(column,binds+i);
            if(!w) return reject_form251(s,"icon grid",i);
            if(!focus && a->enabled) focus=w;
        } else if (a->kind==LIST251) {
            int visible=a->length>0 && a->length<5?a->length:5;
            Arg args[3];
            if(layout && layout[i].ncols) {
                column=XtVaCreateManagedWidget("table",xmRowColumnWidgetClass,column,
                    XmNorientation,XmVERTICAL,XmNspacing,0,XmNmarginWidth,0,XmNmarginHeight,0,NULL);
                XtVaCreateWidget("headings",xmRowColumnWidgetClass,column,
                    XmNorientation,XmHORIZONTAL,XmNspacing,0,XmNmarginWidth,0,XmNmarginHeight,0,NULL);
            }
            XtSetArg(args[0],XmNvisibleItemCount,visible);
            XtSetArg(args[1],XmNselectionPolicy,XmBROWSE_SELECT);
            XtSetArg(args[2],XmNlistSizePolicy,XmCONSTANT);
            w=XmCreateScrolledList(column,"choices",args,3);
            if(!fill_rows251(w,layout?layout+i:NULL,a,binds+i,0)) {return reject_form251(s,"list rows",i);}
            sync_selection251(w,layout?layout[i].selection:NULL,a->length,a->checked);
            if(a->checked>=visible) XmListSetBottomPos(w,a->checked+1);
            if(layout) {
                a->select_all=0;
                XtAddCallback(w,XmNdefaultActionCallback,form_change251,(XtPointer)&binds[i]);
                if(layout[i].height>0) XtVaSetValues(w,XmNheight,layout[i].height,NULL);
            }
            if(layout && layout[i].value>0 && layout[i].value<a->length) XmListSetPos(w,layout[i].value+1);
            XtInsertEventHandler(w,ButtonPressMask|KeyPressMask|
                ((layout && (layout[i].count&LIST_HOVER251))?PointerMotionMask:0),
                False,tree_input251,(XtPointer)&binds[i],XtListHead);
            XtAddCallback(w,XmNextendedSelectionCallback,form_change251,(XtPointer)&binds[i]);
            XtAddCallback(w,XmNbrowseSelectionCallback,form_change251,(XtPointer)&binds[i]);
            XtManageChild(w);
            if (!focus && a->enabled) focus=w;
        } else if (a->kind==CALENDAR251) {
            w=create_calendar251(column,a,&binds[i]);
            if(!w) return reject_form251(s,"calendar headings",i);
            XtSetSensitive(w,a->enabled);
            f->widgets[i]=w;
            continue;
        } else if (a->kind==BUSY251) {
            w=XtVaCreateManagedWidget("busy",xmDrawingAreaWidgetClass,column,
                XmNwidth,20,XmNheight,20,XmNmarginWidth,0,XmNmarginHeight,0,
                XmNtraversalOn,False,XmNresizePolicy,XmRESIZE_NONE,NULL);
            XtSetSensitive(w,a->enabled);
            busy_state251(w,a->checked);
            f->widgets[i]=w;
            continue;
        } else if (a->kind==METER251) {
            int vertical=layout && layout[i].vertical;
            int reverse=layout && layout[i].value;
            XmString caption=a->text && *a->text?XmStringCreateLocalized((char*)a->text):NULL;
            w=XtVaCreateManagedWidget("meter",xmScaleWidgetClass,column,
                XmNorientation,vertical?XmVERTICAL:XmHORIZONTAL,XmNminimum,0,XmNmaximum,100,
                XmNprocessingDirection,vertical?(reverse?XmMAX_ON_BOTTOM:XmMAX_ON_TOP):
                    (reverse?XmMAX_ON_LEFT:XmMAX_ON_RIGHT),
                XmNshowValue,!caption && (!layout || layout[i].count),
                XmNvalue,a->checked,XmNtraversalOn,False,NULL);
            if(caption) {XtVaSetValues(w,XmNtitleString,caption,NULL);XmStringFree(caption);}
            XtSetSensitive(w,False);
            f->widgets[i]=w;
            continue;
        } else if (a->kind==LABEL251 && layout && layout[i].frame==2) {
            w=XtVaCreateManagedWidget("title",xmLabelWidgetClass,column,
                XmNchildType,XmFRAME_TITLE_CHILD,NULL);
        } else if (a->kind==LABEL251) {
            int align=layout?layout[i].value:CELL_START251;
            w=XtVaCreateManagedWidget("label",xmLabelWidgetClass,column,
                XmNalignment,align==CELL_END251?XmALIGNMENT_END:
                    align==CELL_CENTER251?XmALIGNMENT_CENTER:XmALIGNMENT_BEGINNING,NULL);
        } else {
            w=XtVaCreateManagedWidget("action",xmPushButtonWidgetClass,buttons,
                XmNmarginWidth,15,XmNmarginHeight,4,NULL);
            if(layout && a->kind==ACTION251 && layout[i].value==ACTION_HELP251 && change)
                XtAddCallback(w,XmNactivateCallback,dialog_help251,(XtPointer)s);
            else if(layout && a->kind==ACTION251 && layout[i].value==ACTION_CLICK251 && change)
                XtAddCallback(w,XmNactivateCallback,form_change251,(XtPointer)&binds[i]);
            else {
                choices[i].result=&f->result; choices[i].value=i;
                XtAddCallback(w,XmNactivateCallback,choose251,(XtPointer)&choices[i]);
            }
        }
        f->widgets[i]=w;
        XtSetSensitive(a->kind==SPIN251?XtParent(XtParent(w)):w,a->enabled);
        if (a->kind!=MULTILINE251 && a->kind!=FIELD251 && a->kind!=SPIN251 && a->kind!=LIST251) label251(w,a->text);
    }
    if(layout) for(i=0;i<fields;i++) {
        int p=layout[i].parent;
        if(p>=0 && items[p].kind==VIEW251 && layout[p].value==VIEW_CONTENT251) {
            Widget outer=grid_child251(f->widgets[p],f->widgets[i]);
            if(!outer || outer==f->widgets[i]) return reject_form251(s,"scroll content",i);
            f->widgets[p]=outer;
            binds[p].scrollChild=f->widgets[i];
        }
    }
    if(layout) for(i=0;i<count;i++) {
        struct widgetops251 *ops=layout[i].ops;
        if(!ops) continue;
        bind_widget251(f->widgets[i],ops,popup,f,i);
        if(items[i].kind==CHECK251 && items[i].checked==2) mixed_state251(ops->handle,1);
        if(items[i].kind==LIST251 && !restore_cursor251(f,i))
            return reject_form251(s,"list cursor",i);
        if(items[i].kind==TOOLS251 && ops->handle)
            watch_tool_items251((struct widget_binding251*)ops->handle);
        if(!items[i].enabled && !sensitive_row251(f,i))
            return reject_form251(s,"disabled control",i);
        if(items[i].kind==VIEW251 && (layout[i].value==VIEW_MANAGED251 ||
           layout[i].value==VIEW_MANAGED_CANVAS251)) {
            struct widget_binding251 *b=(struct widget_binding251*)ops->handle;
            if(!b) return reject_form251(s,"managed view",i);
            b->view=managed_view251(f->widgets[i]);
        } else if(items[i].kind==MULTILINE251 ||
                  (items[i].kind==VIEW251 && layout[i].value!=VIEW_FILL_CANVAS251)) {
            struct widget_binding251 *b=(struct widget_binding251*)ops->handle;
            if(!b || !observe_scroll251(b,&f->bindings[i],items[i].kind==MULTILINE251))
                return reject_form251(s,"native scrollbars",i);
            if(items[i].kind==VIEW251 && !ops->op(b,VIEWPOLICY251,&layout[i].count))
                return reject_form251(s,"scroll policy",i);
        }
        if(ops->local && (!ops->op || !ops->op(ops->handle,ATTACHLOCAL251,NULL))) {return reject_form251(s,"local events",i);}
        if(ops->icon && (!ops->op || !ops->op(ops->handle,ICON251,NULL))) {return reject_form251(s,"icon",i);}
        if(ops->style && (!ops->op || !ops->op(ops->handle,STYLE251,NULL))) {return reject_form251(s,"style",i);}
        if(ops->edit && ops->op) {
            ops->op(ops->handle,EDITCONFIG251,NULL);
            if(ops->edit->align && !ops->op(ops->handle,ALIGNFIELD251,NULL)) {return reject_form251(s,"alignment",i);}
        }
        if((ops->inputFlags&INITIAL251) && ops->canFocus!=0 && items[i].enabled &&
           XtIsSensitive(f->widgets[i])) focus=f->widgets[i];
        else if(focus==f->widgets[i] && ops->canFocus==0) focus=NULL;
        /* An option menu copies its history item's label into the
           cascade gadget during layout. Keep the text for measurement. */
        if(items[i].kind!=COMBO251 && !form_caption251(f,i))
            return reject_form251(s,"disabled caption",i);
    }
    if(layout) {
        if(!group_sizes251(f)) {return reject_form251(s,"size groups",-1);}
        /* Rows are parent-first. Manage the selected page after its
           descendants have negotiated their sizes, before an enclosing
           grid or split measures the book. Otherwise an XmForm can pin
           the book to the height of its tab strip for the entire mount. */
        for(i=fields-1;i>=0;--i) {
            if(items[i].kind==BOOK251) show_page251(f,i);
            if((items[i].kind==GRID251 ||
                (items[i].kind==GROUPBOX251 && XmIsForm(f->widgets[i]))) && !arrange_grid251(f,i))
                return reject_form251(s,"grid",i);
            if(items[i].kind==SPLIT251 && !arrange_split251(f,i))
                return reject_form251(s,"split panes",i);
        }
    }
    s->popup=popup;s->board=board;
    if(embedded) {
        Widget child=NULL;
        for(i=0;i<fields;i++) if(layout[i].parent<0) {
            Widget outer=grid_child251(board,f->widgets[i]);
            if(!outer || (child && child!=outer)) return reject_form251(s,"panel root",i);
            child=outer;
        }
        if(!child) return reject_form251(s,"empty panel",-1);
        XtVaSetValues(child,XmNtopAttachment,XmATTACH_FORM,XmNbottomAttachment,XmATTACH_FORM,
            XmNleftAttachment,XmATTACH_FORM,XmNrightAttachment,XmATTACH_FORM,NULL);
    } else if(popup) {
        XtAddEventHandler(shell,KeyPressMask|ButtonPressMask,False,popup_event251,(XtPointer)s);
        XtVaSetValues(shell,XtNallowShellResize,True,NULL);
    } else {
        s->cancelButton=cancel>=0?f->widgets[cancel]:NULL;
        XtVaSetValues(board,XmNdefaultButton,def<0?NULL:f->widgets[def],
            XmNcancelButton,s->cancelButton,XmNinitialFocus,focus,NULL);
        XmAddWMProtocolCallback(shell,XInternAtom(display,"WM_DELETE_WINDOW",False),
            dismiss_dialog251,(XtPointer)s);
        if(!s->cancelButton)
            XtInsertEventHandler(shell,KeyPressMask,False,dialog_escape251,(XtPointer)s,XtListHead);
    }
    s->parent=parent;
    s->window=(!popup && layout && count)?layout[0].window:NULL;
    if(s->window && !embedded) {
        struct widgetops251 *ops=s->window->ops;
        f->rootOps=ops;
        bind_widget251(board,ops,0,f,-1);
        if(ops && ops->local && (!ops->op || !ops->op(ops->handle,ATTACHLOCAL251,NULL))) {return reject_form251(s,"local events after layout",i);}
        XtVaSetValues(shell,XtNallowShellResize,True,NULL);
    }
    if(popup && layout[count].ops) {
        struct widgetops251 *ops=layout[count].ops;
        s->popupOps=ops;
        f->rootOps=ops;
        bind_widget251(board,ops,1,f,-1);
        if(ops->local && (!ops->op || !ops->op(ops->handle,ATTACHLOCAL251,NULL))) {return reject_form251(s,"window events",-1);}
    }
    if((embedded || f->rootOps) && change) XtAddCallback(board,XmNhelpCallback,dialog_help251,(XtPointer)s);
    if(layout) listen_form251(f);
    if(viewport) {
        Dimension bw=0,bh=0;
        int across=count-fields,rows=1;
        if(buttons) {
            XtVaSetValues(buttons,XmNbottomAttachment,XmATTACH_FORM,
                XmNleftAttachment,XmATTACH_FORM,XmNrightAttachment,XmATTACH_FORM,NULL);
            XtVaGetValues(buttons,XmNwidth,&bw,XmNheight,&bh,NULL);
            while(bw>sw-32 && rows<across && rows<SHRT_MAX) {
                ++rows;
                XtVaSetValues(buttons,XmNnumColumns,rows,NULL);
                XtVaGetValues(buttons,XmNwidth,&bw,XmNheight,&bh,NULL);
            }
        }
        if(sw<=32 || sh<=bh+80 || bw>sw-16) {return reject_form251(s,"action geometry",-1);}
        XtVaGetValues(root,XmNwidth,&width,XmNheight,&height,NULL);
        {
            XtWidgetGeometry wanted;
            memset(&wanted,0,sizeof(wanted));
            XtQueryGeometry(root,NULL,&wanted);
            if((wanted.request_mode&CWWidth) && wanted.width>width) width=wanted.width;
            if((wanted.request_mode&CWHeight) && wanted.height>height) height=wanted.height;
            /* Leave room for the clip window's focus highlight. */
            if(width<sw-40) width+=8;
            if(height<sh-bh-80) height+=8;
            if(getenv("SST251_DIALOG_TRACE"))
                fprintf(stderr,"viewport251 %s %ux%u actions %ux%u\n",title,width,height,bw,bh);
        }
        XtVaSetValues(viewport,XmNbottomAttachment,buttons?XmATTACH_WIDGET:XmATTACH_FORM,XmNbottomWidget,buttons,
            XmNbottomOffset,buttons?8:0,XmNwidth,width>sw-32?sw-32:width,
            XmNheight,height>sh-bh-72?sh-bh-72:height,NULL);
        XtManageChild(viewport);
    }
    XtManageChild(board);
    XtRealizeWidget(shell);
    if(s->window) {
        struct window251 *v=s->window;
        XWindowAttributes a;
        v->session=s;v->invoke=invoke_window251;v->xid=XtWindow(shell);v->display=display;
        v->screen=XScreenNumberOfScreen(XtScreen(shell));
        if(!XGetWindowAttributes(display,v->xid,&a)) { return reject_form251(s,"window attributes",-1); }
        v->visual=a.visual;
        if(v->ops && v->ops->target && (!v->ops->op || !v->ops->op(v->ops->handle,ATTACHDROP251,NULL))) {
            return reject_form251(s,"window drop target",-1);
        }
        if(embedded) {
            v->width=a.width;v->height=a.height;
            XReparentWindow(display,XtWindow(shell),parent,0,0);
        } else if((v->width>0 || v->height>0) && !invoke_window251(s,WSIZE251)) { return reject_form251(s,"window size",-1); }
    }
    if(layout) for(i=0;i<count;i++) {
        struct widgetops251 *ops=layout[i].ops;
        if(items[i].kind==COMBO251 && !form_caption251(f,i))
            return reject_form251(s,"disabled option caption",i);
        if(ops && ops->target && (!ops->op || !ops->op(ops->handle,ATTACHDROP251,NULL))) {
            return reject_form251(s,"widget drop target",i);
        }
        if(ops && ops->axes && ops->op) {
            int axis;
            for(axis=0;axis<2;axis++) if(ops->axes[axis].mask && !ops->op(ops->handle,WRITEAXIS251,&axis)) {
                return reject_form251(s,"scroll axis",i);
            }
        }
        if(ops && ops->busy && ops->op) ops->op(ops->handle,APPLY251,NULL);
    }
    XtVaGetValues(shell,XmNwidth,&width,XmNheight,&height,NULL);
    sw=WidthOfScreen(XtScreen(shell)); sh=HeightOfScreen(XtScreen(shell));
    if (!embedded && (width+16>sw || height+48>sh)) { return reject_form251(s,"screen bounds",-1); }
    if(embedded) {
        /* Do not take the document's keyboard focus on initial mapping. */
        focus=NULL;
        for(i=0;i<fields;++i) if(layout[i].ops && (layout[i].ops->inputFlags&INITIAL251)
           && items[i].enabled && layout[i].ops->canFocus!=0) {focus=f->widgets[i];break;}
    } else if(popup) {
        if(!place_popup251(s,width,height,sw,sh)) return reject_form251(s,"popover anchor",-1);
    } else if(s->window) {
        if(!invoke_window251(s,WPLACE251)) {return reject_form251(s,"placement",-1);}
        if(!s->window->resizable)
            XtVaSetValues(shell,XtNminWidth,width,XtNmaxWidth,width,XtNminHeight,height,XtNmaxHeight,height,NULL);
    } else XtVaSetValues(shell,XtNx,(sw-width)/2,XtNy,(sh-height)/2,NULL);
    if (parent && !popup && !embedded && !XSetTransientForHint(display,XtWindow(shell),parent))
        return reject_form251(s,"transient parent",-1);
    if(s->window && !embedded) {
        s->clientWidth=width;s->clientHeight=height;
        XtAddEventHandler(shell,StructureNotifyMask,False,dialog_geometry251,(XtPointer)s);
    }
    if(!s->window || s->window->modal) {XtAddGrab(shell,True,False);s->grabbed=1;}
    {
        int show=1;
        struct localwindow251 *peer=s->window && s->window->ops?s->window->ops->local:NULL;
        for(;peer;peer=peer->next)
            if(!peer->disposed && !peer->child && !peer->visible) show=0;
        s->hidden=!show;
        if(show) XtMapWidget(shell);
        else if(s->grabbed) {XtRemoveGrab(shell);s->grabbed=0;}
    }
    s->shell=shell;
    if(popup) {
        XSync(display,False);
        if(XtGrabPointer(shell,True,ButtonPressMask|ButtonReleaseMask,GrabModeAsync,GrabModeAsync,
                         None,None,CurrentTime)!=GrabSuccess) {
            s->popup=0;close_form251(s);return NULL;
        }
        if(XtGrabKeyboard(shell,True,GrabModeAsync,GrabModeAsync,CurrentTime)!=GrabSuccess) {
            XtUngrabPointer(shell,CurrentTime);s->popup=0;close_form251(s);return NULL;
        }
    }
    if (focus) {
        XmProcessTraversal(focus,XmTRAVERSE_CURRENT);
        for (i=0;i<fields;i++) if (f->widgets[i]==focus && items[i].select_all && (items[i].kind==FIELD251 || items[i].kind==MULTILINE251 || items[i].kind==SPIN251)) {
            XmTextPosition end;
            if (items[i].kind==MULTILINE251) {
                end=XmTextGetLastPosition(focus);
                XmTextSetInsertionPosition(focus,end);
                XmTextSetSelection(focus,0,end,CurrentTime);
                continue;
            }
            end=XmTextFieldGetLastPosition(focus);
            XmTextFieldSetInsertionPosition(focus,end);
            XmTextFieldSetSelection(focus,0,end,CurrentTime);
        }
    }
    if(layout) for(i=0;i<fields;i++) {
        struct widgetops251 *ops=layout[i].ops;
        if(ops && ops->edit && ops->edit->positioned && ops->op)
            ops->op(ops->handle,SELECTTEXT251,NULL);
    }
    XFlush(display);
    return s;
}

int sst251_form_v33(unsigned long parent,const char *title,struct item251 *items,
                int fields,int count,int def,int cancel,change251 change,void *model,struct layout251 *layout) {
    int answer;
    struct form_session251 *s=make_form251(parent,title,items,fields,count,def,cancel,change,model,layout);
    if (!s) return -1;
    s->f.older=live_form251;
    live_form251=&s->f;
    while(s->f.result==-2) {
        XtAppProcessEvent(ctx,XtIMAll);
        if(top_session251()!=s || pending_prompt251) drain_form251();
    }
    answer=s->f.result;
    if(answer==REMOUNT251 && !remember_form251(&s->f)) {
        fprintf(stderr,"weld251 failed to preserve dialog input state\n");
        answer=-1;
    }
    unlink_form251(s);
    return answer;
}

drop251 sst251_begin_form_v33(unsigned long parent,const char *title,struct item251 *items,
                int fields,int count,int def,int cancel,change251 change,void *model,finish251 done,struct layout251 *layout) {
    struct form_session251 *next;
    if((pending_prompt251 && cancel!=INLINE_PANEL251) || !done || !model || find_model251(model)) return NULL;
    /* Only one popup may own the pointer and keyboard grabs. */
    if(cancel!=INLINE_PANEL251 && top_session251() && top_session251()->popup) return NULL;
    next=make_form251(parent,title,items,fields,count,def,cancel,change,model,layout);
    if (!next) return NULL;
    next->finish=done;
    link_session251(next);
    return drop_form251;
}

int sst251_form_v2(unsigned long p,const char *t,struct item251 *a,int n,int c,int d,int x,change251 cb,void *m) {
    return sst251_form_v33(p,t,a,n,c,d,x,cb,m,NULL);
}
drop251 sst251_begin_form_v2(unsigned long p,const char *t,struct item251 *a,int n,int c,int d,int x,change251 cb,void *m,finish251 done) {
    return sst251_begin_form_v33(p,t,a,n,c,d,x,cb,m,done,NULL);
}
