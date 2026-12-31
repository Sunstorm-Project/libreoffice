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
            XmNminimum,r->lower,XmNmaximum,r->upper,XmNscaleMultiple,r->page,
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
};
struct binding251 { struct form251 *form; int index; Widget editor; int edit_action,edit_column; const char *edit_value; };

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

/* One timer per active indicator. Stop it on destruction, even during cancellation. */
struct busy251 { Widget w; XtIntervalId timer; unsigned frame; };
static void tick_busy251(XtPointer data,XtIntervalId *unused) {
    struct busy251 *b=(struct busy251 *)data;
    const char *frames[]={"|","/","-","\\"};
    label251(b->w,frames[b->frame++ % 4]);
    b->timer=XtAppAddTimeOut(XtWidgetToApplicationContext(b->w),250,tick_busy251,(XtPointer)b);
}
static void destroy_busy251(Widget w,XtPointer data,XtPointer unused) {
    struct busy251 *b=(struct busy251 *)data;
    if (b->timer) XtRemoveTimeOut(b->timer);
    XtFree((char *)b);
}
static void busy_state251(Widget w,int active) {
    struct busy251 *b=NULL;
    XtVaGetValues(w,XmNuserData,&b,NULL);
    if (!b) {
        b=(struct busy251 *)XtCalloc(1,sizeof(*b));
        b->w=w;
        XtVaSetValues(w,XmNuserData,b,NULL);
        XtAddCallback(w,XmNdestroyCallback,destroy_busy251,(XtPointer)b);
    }
    if (active && !b->timer) tick_busy251((XtPointer)b,NULL);
    if (!active) {
        if (b->timer) XtRemoveTimeOut(b->timer);
        b->timer=0;
        label251(w," ");
    }
}
static struct form251 *live_form251;
void sst251_indicator_v1(void *model,int index,int value) {
    struct form251 *f=live_form251;
    if (!f || f->model!=model || index<0 || index>=f->count) return;
    if (f->items[index].kind==METER251) XmScaleSetValue(f->widgets[index],value);
    if (f->items[index].kind==BUSY251) busy_state251(f->widgets[index],value);
}
static void form_change251(Widget,XtPointer,XtPointer);
#include "native-calendar251.inc"
#include "native-canvas251.inc"
#include "native-command251.inc"
#include "native-select251.inc"
#include "native-tree251.inc"
#include "native-columns251.inc"
#include "native-layout251.inc"
#include "native-widgetops251.inc"
static void sync_change251(struct form251 *,int,int);
static void entry_key251(Widget field,XtPointer data,XEvent *ev,Boolean *dispatch) {
    struct binding251 *b=(struct binding251 *)data;
    struct form251 *f=b->form;
    KeySym sym;
    int ok,async=(f==live_form251);
    (void)field;
    if(ev->type!=KeyPress || (ev->xkey.state&(ShiftMask|ControlMask|Mod1Mask))) return;
    sym=XLookupKeysym(&ev->xkey,0);
    if(sym!=XK_Return && sym!=XK_KP_Enter) return;
    *dispatch=False;
    if(f->updating || f->result!=-2) return;
    ok=f->change(f->model,b->index,NULL,ENTRY_ACTIVATE251);
    sync_change251(f,async,ok);
    if(async && f!=live_form251) return;
    if(ok==ENTRY_DEFAULT251 && f->result==-2) *dispatch=1;
}
static void form_change251(Widget w,XtPointer data,XtPointer event) {
    struct binding251 *b=(struct binding251 *)data;
    struct form251 *f=b->form;
    int i=b->index,ok,async=(f==live_form251);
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
    } else if (f->items[i].kind==TOOLS251 || f->items[i].kind==MENU251) {
        int value=0;
        XtVaGetValues(w,XmNuserData,&value,NULL);
        ok=f->change(f->model,i,NULL,value-1);
    } else if (f->items[i].kind==LINK251 || f->items[i].kind==PUSH251) {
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
        if(cell<=42 && event && ((XmPushButtonCallbackStruct *)event)->click_count>1) cell+=100;
        ok=f->change(f->model,i,NULL,cell);
    } else if (f->items[i].kind==MULTILINE251) {
        char *value=XmTextGetString(w);
        if (!value) return;
        ok=f->change(f->model,i,value,0);
        XtFree(value);
    } else if (f->items[i].kind==FIELD251 || f->items[i].kind==SPIN251) {
        char *s=XmTextFieldGetString(w);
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
            if(e->reason==XmCR_DEFAULT_ACTION) action[0]='5';
            if(e->reason<0 && e->reason>=-4) action[0]='0'-e->reason;
            if(cell.column<0 && !action[0] && f->layout && f->layout[i].selection) {
                struct selection251 *sel=f->layout[i].selection;
                sel->dirty=1;
                sel->count=e->reason==XmCR_EXTENDED_SELECT?e->selected_item_count:0;
                sel->positions=sel->count?e->selected_item_positions:NULL;
            }
            ok=f->change(f->model,i,cell.column>=0?(const char *)&cell:action[0]?action:NULL,
                         e->item_position-1);
        }
    } else ok=f->change(f->model,i,NULL,XmToggleButtonGetState(w));
    sync_change251(f,async,ok);
}
static void sync_change251(struct form251 *f,int async,int ok) {
    int i;
    if (async && f!=live_form251) return;
    if (ok==REMOUNT251) { f->result=REMOUNT251; return; }
    if (ok<0) return;
    if (!ok) { f->result=-1; return; }
    for (i=0;i<f->count;i++) {
        struct item251 *a=f->items+i;
        if(a->kind==TOOLHOST251) continue; /* managed by the toolbar */
        if(a->kind==GROUPBOX251 && f->layout && f->layout[i].frame==1) {
            Widget title=XtNameToWidget(f->widgets[i],"caption");
            if(title && a->text && *a->text) {label251(title,a->text);XtManageChild(title);}
            else if(title) XtUnmanageChild(title);
        }
        if(a->kind==GROUPBOX251 || a->kind==GRID251 || a->kind==SEPARATOR251) {
            XtSetSensitive(f->widgets[i],a->enabled);
            continue;
        }
        if(a->kind==MESSAGE251) continue;
        if (a->kind==FIELD251 && f->layout) {
            char *current=XmTextFieldGetString(f->widgets[i]);
            if(current && strcmp(current,a->text)) {
                f->updating=1;
                XmTextFieldSetString(f->widgets[i],(char *)a->text);
                f->updating=0;
            }
            if(current) XtFree(current);
        }
        if (a->kind==SPIN251) {
            Widget field=f->widgets[i];
            char *current=XmTextFieldGetString(field);
            XtSetSensitive(XtParent(XtParent(field)),a->enabled);
            if (strcmp(current,a->text)) {
                f->updating=1;
                XmTextFieldSetString(field,(char *)a->text);
                XmTextFieldSetInsertionPosition(field,XmTextFieldGetLastPosition(field));
                f->updating=0;
            }
            XtFree(current);
            continue;
        }
        if (a->kind==RANGE251 || a->kind==SCROLL251) {
            XtSetSensitive(f->widgets[i],a->enabled);
            range_resources251(f->widgets[i],a);
            continue;
        }
        if (a->kind==TOOLS251 || a->kind==MENU251) {
            Widget pane=f->widgets[i];
            XtSetSensitive(pane,a->enabled);
            if(a->kind==MENU251) {
                label251(pane,a->text);
                XtVaGetValues(pane,XmNsubMenuId,&pane,NULL);
            }
            if(!refresh_commands251(pane,f->layout[i].commands,a->length)) {
                f->result=-1;return;
            }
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
            if(state->entry) {
                struct widgetops251 *ops=f->layout[i].ops;
                char *current=XmTextFieldGetString(f->widgets[i]);
                if(current && strcmp(current,state->entry)) {
                    XmTextFieldSetString(f->widgets[i],(char *)state->entry);
                    if(ops && ops->edit && ops->edit->positioned && ops->op)
                        ops->op(ops->handle,SELECTTEXT251,NULL);
                }
                if(current) XtFree(current);
            }
            if(a->select_all) {
                combo_rows251(f->widgets[i],a,&f->bindings[i]);
                a->select_all=0;
            }
            f->updating=0;
            if(!form_caption251(f,i)) {f->result=-1;return;}
            continue;
        }
        if (a->kind>=BOOK251 && a->kind<=EXPAND251) {
            if(a->kind==BOOK251)
                show_page251(f,i);
            if(a->kind==EXPAND251) {
                if(a->checked) XtManageChild(f->widgets[i]); else XtUnmanageChild(f->widgets[i]);
            }
            continue;
        }
        if (a->kind==CALENDAR251) {
            XtSetSensitive(f->widgets[i],a->enabled);
            update_calendar251(f->widgets[i],a);
            continue;
        }
        if (a->kind==BUSY251) {
            busy_state251(f->widgets[i],a->checked);
            continue;
        }
        if (a->kind==METER251) {
            XmScaleSetValue(f->widgets[i],a->checked);
            continue;
        }
        XtSetSensitive(f->widgets[i],a->enabled);
        if (a->kind==TOGGLE251 || a->kind==CHECK251 || a->kind==RADIO251) {
            /* Motif 1.2 has no XmNtoggleMode. The mixed label carries
               the dash, and the first user click selects the box. */
            if(a->kind==CHECK251) XtVaSetValues(f->widgets[i],XmNindicatorOn,a->checked!=2,NULL);
            XmToggleButtonSetState(f->widgets[i],a->checked==1,False);
        }
        if (a->kind==LIST251) {
            if(f->layout && a->select_all) {
                if(!fill_rows251(f->widgets[i],f->layout+i,a,f->bindings+i,1)) {f->result=-1;return;}
                a->select_all=0;
            }
            sync_selection251(f->widgets[i],f->layout?f->layout[i].selection:NULL,a->length,a->checked);
            if(f->layout && f->layout[i].ops && f->layout[i].ops->art) {
                struct widget_binding251 *binding=f->layout[i].ops->handle;
                if(binding && !binding->watchingRows) {watch_rows251(binding,1);binding->watchingRows=1;}
                queue_rows251(binding);
            }
        } else if (a->kind!=FIELD251 && a->kind!=MULTILINE251) {
            struct widgetops251 *ops=f->layout?f->layout[i].ops:NULL;
            if(ops && ops->style && ops->style->wrap) wrap_label251(f->widgets[i],a->text,ops->width);
            else if(label251(f->widgets[i],a->text) && ops && ops->icon && ops->handle
                    && !button_icon251(ops->handle)) {f->result=-1;return;}
            if(!form_caption251(f,i)) {f->result=-1;return;}
        }
    }
}

static void spin_commit251(Widget field,XtPointer data,XtPointer unused) {
    form_change251(field,data,NULL);
}
static void spin_key251(Widget field,XtPointer data,XEvent *ev,Boolean *dispatch) {
    KeySym sym;
    Widget arrow;
    if (ev->type!=KeyPress || (ev->xkey.state&(ShiftMask|ControlMask|Mod1Mask))) return;
    sym=XLookupKeysym(&ev->xkey,0);
    if (sym!=XK_Up && sym!=XK_Down) return;
    arrow=XtNameToWidget(XtParent(XtParent(field)),sym==XK_Up?"up":"down");
    if (!arrow) return;
    *dispatch=False;
    form_change251(arrow,data,NULL);
}

struct form_session251 {
    struct form251 f;
    struct form_session251 *parent_session;
    struct choice251 *choices;
    struct binding251 *binds;
    Widget shell,board;
    struct widgetops251 *popupOps;
    int popup,grabbed;
    struct collapsed251 *collapsed;
    Window parent;
    struct window251 *window;
    finish251 finish;
};
static struct form_session251 *active251;
#include "native-popover251.inc"
#include "native-collapse251.inc"
#include "native-window251.inc"
#include "native-sizes251.inc"
#include "native-grid251.inc"
static void drain_form251(void) {
    struct form_session251 *s=active251;
    if (pending_prompt251) { drain_prompt251(); return; }
    if (s && s->f.result!=-2) {
        int answer=s->f.result;
        s->f.result=-2;
        s->finish(s->f.model,answer);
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
static void retire_form251(struct form_session251 *s) {
    int i;
    s->f.updating=1;
    for(i=0;i<s->f.count;i++)
        if(s->f.widgets[i] && s->f.items[i].kind==CANVAS251)
            detach_canvas251(s->f.widgets[i]);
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
        if(!invoke_window251(s,WREAD251))
            fprintf(stderr,"weld251 cannot read native dialog frame before destruction\n");
        if(s->collapsed) {v->width=s->collapsed->width;v->height=s->collapsed->height;}
        if(v->ops && v->ops->handle) unlink_widget251((struct widget_binding251 *)v->ops->handle);
        v->session=NULL;v->invoke=NULL;v->xid=0;v->display=NULL;v->visual=NULL;
        s->window=NULL;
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
static void drop_form251(void *ptr) {
    struct form_session251 *s=active251;
    if(!s) return;
    if(s->f.model!=ptr) {
        if(!s->parent_session || s->parent_session->f.model!=ptr) return;
        struct form_session251 *parent=s->parent_session;
        s->parent_session=NULL;
        active251->f.result=-1;
        close_form251(parent);
        /* The child still owns its shell until completion is dispatched. */
        return;
    }
    active251=s->parent_session;
    live_form251=active251?&active251->f:NULL;
    close_form251(s);
}
static struct form_session251 *reject_form251(struct form_session251 *s,const char *stage,int row) {
    int kind=row>=0 && row<s->f.count?s->f.items[row].kind:-1;
    fprintf(stderr,"weld251 native form stage=%s row=%d kind=%d\n",stage,row,kind);
    retire_form251(s);
    return NULL;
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
    if (!display || !ctx || fields<0 || def>=count || (!popup && (cancel<fields || cancel>=count))) return NULL;
    s=calloc(1,sizeof(*s));
    if (!s) return NULL;
    s->f.widgets=calloc(count,sizeof(*s->f.widgets));
    s->choices=calloc(count,sizeof(*s->choices));
    s->binds=calloc(fields,sizeof(*s->binds));
    if (!s->f.widgets || !s->choices || (fields && !s->binds)) {
        free_session251(s);
        return NULL;
    }
    f=&s->f; f->layout=layout; choices=s->choices; binds=s->binds;
    f->bindings=binds; f->items=items; f->count=count; f->change=change; f->model=model; f->result=-2;
    /* Popups can host the same input-method clients as ordinary dialogs. */
    shell=XtVaAppCreateShell("dialog","Office",topLevelShellWidgetClass,display,
        XtNoverrideRedirect,popup?True:False,
        XtNtitle,*title?title:"LibreOffice",XmNdeleteResponse,XmDO_NOTHING,
        XtNmappedWhenManaged,False,NULL);
    s->shell=shell;
    XtAddCallback(shell,XmNdestroyCallback,release_form251,(XtPointer)s);
    sw=WidthOfScreen(XtScreen(shell)); sh=HeightOfScreen(XtScreen(shell));
    /* Leave prompts and override-redirect popups alone. Keep the action
       row outside the scroll area, including when changing book pages. */
    if(layout && !popup && fields && items[0].kind!=MESSAGE251) {
        board=XtVaCreateWidget("dialog",xmFormWidgetClass,shell,NULL);
        viewport=XtVaCreateWidget("fields",xmScrolledWindowWidgetClass,board,
            XmNscrollingPolicy,XmAUTOMATIC,XmNscrollBarDisplayPolicy,XmAS_NEEDED,
            XmNshadowThickness,0,XmNtopAttachment,XmATTACH_FORM,
            XmNleftAttachment,XmATTACH_FORM,XmNrightAttachment,XmATTACH_FORM,NULL);
    } else board=XtVaCreateWidget("dialog",xmBulletinBoardWidgetClass,shell,NULL);
    column=XtVaCreateManagedWidget("content",xmRowColumnWidgetClass,viewport?viewport:board,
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
        if (i<fields) { binds[i].form=f; binds[i].index=i; }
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
        if(a->kind==GRID251) {
            f->widgets[i]=XtVaCreateManagedWidget("grid",xmFormWidgetClass,column,
                XmNresizePolicy,XmRESIZE_ANY,NULL);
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
        if(a->kind==TOOLS251 || a->kind==MENU251) {
            Widget pane;
            if(a->kind==MENU251) {
                Widget bar=XmCreateMenuBar(column,"menubar",NULL,0);
                pane=XmCreatePulldownMenu(bar,"commands",NULL,0);
                w=XtVaCreateManagedWidget("commands",xmCascadeButtonWidgetClass,bar,XmNsubMenuId,pane,NULL);
                label251(w,a->text);
                XtManageChild(bar);
            } else {
                pane=w=XtVaCreateManagedWidget("tools",xmRowColumnWidgetClass,column,
                    XmNorientation,layout[i].vertical?XmVERTICAL:XmHORIZONTAL,NULL);
            }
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
               layout[layout[i].parent].value==VIEW_FILL_CANVAS251) {
                XtVaSetValues(w,XmNtopAttachment,XmATTACH_FORM,XmNbottomAttachment,XmATTACH_FORM,
                    XmNleftAttachment,XmATTACH_FORM,XmNrightAttachment,XmATTACH_FORM,
                    XmNtopOffset,2,XmNbottomOffset,2,XmNleftOffset,2,XmNrightOffset,2,NULL);
            }
            f->widgets[i]=w;
            XtSetSensitive(w,a->enabled);
            continue;
        }
        if(a->kind==LINK251 || a->kind==PUSH251) {
            w=XtVaCreateManagedWidget(a->kind==PUSH251?"button":"link",xmPushButtonWidgetClass,column,NULL);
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
            f->widgets[i]=layout_widget251(column,a,&layout[i],&binds[a->kind==PAGE251?layout[i].parent:i]);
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
            }
            f->widgets[i]=w;
            XtSetSensitive(w,a->enabled);
            continue;
        } else if (a->kind==MULTILINE251) {
            Arg args[5];
            XtSetArg(args[0],XmNeditMode,XmMULTI_LINE_EDIT);
            XtSetArg(args[1],XmNrows,5);
            XtSetArg(args[2],XmNcolumns,layout && layout[i].ops && layout[i].ops->edit?
                layout[i].ops->edit->columns:36);
            XtSetArg(args[3],XmNvalue,a->text);
            XtSetArg(args[4],XmNeditable,!a->checked);
            w=XmCreateScrolledText(edit_host251(column),"text",args,5);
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
                XtInsertEventHandler(w,KeyPressMask,False,spin_key251,(XtPointer)&binds[i],XtListHead);
            } else XtInsertEventHandler(w,KeyPressMask,False,entry_key251,(XtPointer)&binds[i],XtListHead);
            if (a->length>0) XmTextFieldSetMaxLength(w,a->length);
            if (!focus && a->enabled) focus=w;
            XtAddCallback(w,XmNvalueChangedCallback,form_change251,(XtPointer)&binds[i]);
        } else if (a->kind==TOGGLE251 || a->kind==CHECK251 || a->kind==RADIO251) {
            w=XtVaCreateManagedWidget(a->kind==RADIO251?"radio":"check",xmToggleButtonWidgetClass,column,
                XmNindicatorOn,a->kind!=TOGGLE251 && a->checked!=2,XmNindicatorType,a->kind==RADIO251?XmONE_OF_MANY:XmN_OF_MANY,
                XmNset,a->checked==1,XmNalignment,XmALIGNMENT_BEGINNING,NULL);
            XtAddCallback(w,XmNvalueChangedCallback,form_change251,(XtPointer)&binds[i]);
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
            XtInsertEventHandler(w,ButtonPressMask|KeyPressMask,False,tree_input251,(XtPointer)&binds[i],XtListHead);
            XtAddCallback(w,XmNextendedSelectionCallback,form_change251,(XtPointer)&binds[i]);
            XtAddCallback(w,XmNbrowseSelectionCallback,form_change251,(XtPointer)&binds[i]);
            XtManageChild(w);
            if (!focus && a->enabled) focus=w;
        } else if (a->kind==CALENDAR251) {
            w=create_calendar251(column,a,&binds[i]);
            XtSetSensitive(w,a->enabled);
            f->widgets[i]=w;
            continue;
        } else if (a->kind==BUSY251) {
            w=XtVaCreateManagedWidget("busy",xmLabelWidgetClass,column,XmNrecomputeSize,False,NULL);
            busy_state251(w,a->checked);
            f->widgets[i]=w;
            continue;
        } else if (a->kind==METER251) {
            w=XtVaCreateManagedWidget("meter",xmScaleWidgetClass,column,
                XmNorientation,XmHORIZONTAL,XmNminimum,0,XmNmaximum,100,
                XmNshowValue,True,XmNvalue,a->checked,XmNtraversalOn,False,NULL);
            XtSetSensitive(w,False);
            f->widgets[i]=w;
            continue;
        } else if (a->kind==LABEL251 && layout && layout[i].frame==2) {
            w=XtVaCreateManagedWidget("title",xmLabelWidgetClass,column,
                XmNchildType,XmFRAME_TITLE_CHILD,NULL);
        } else if (a->kind==LABEL251) {
            w=XtVaCreateManagedWidget("label",xmLabelWidgetClass,column,
                XmNalignment,XmALIGNMENT_BEGINNING,NULL);
        } else {
            w=XtVaCreateManagedWidget("action",xmPushButtonWidgetClass,buttons,
                XmNmarginWidth,15,XmNmarginHeight,4,NULL);
            choices[i].result=&f->result; choices[i].value=i;
            XtAddCallback(w,XmNactivateCallback,choose251,(XtPointer)&choices[i]);
        }
        f->widgets[i]=w;
        XtSetSensitive(a->kind==SPIN251?XtParent(XtParent(w)):w,a->enabled);
        if (a->kind!=MULTILINE251 && a->kind!=FIELD251 && a->kind!=SPIN251 && a->kind!=LIST251) label251(w,a->text);
    }
    if(layout) for(i=0;i<count;i++) {
        struct widgetops251 *ops=layout[i].ops;
        if(!ops) continue;
        bind_widget251(f->widgets[i],ops,popup,f);
        if(ops->local && (!ops->op || !ops->op(ops->handle,ATTACHLOCAL251,NULL))) {return reject_form251(s,"local events",i);}
        if(ops->icon && (!ops->op || !ops->op(ops->handle,ICON251,NULL))) {return reject_form251(s,"icon",i);}
        if(ops->style && (!ops->op || !ops->op(ops->handle,STYLE251,NULL))) {return reject_form251(s,"style",i);}
        if(ops->edit && ops->op) {
            ops->op(ops->handle,EDITCONFIG251,NULL);
            if(ops->edit->align && !ops->op(ops->handle,ALIGNFIELD251,NULL)) {return reject_form251(s,"alignment",i);}
        }
        if(ops->focus && ops->canFocus!=0) focus=f->widgets[i];
        else if(focus==f->widgets[i] && ops->canFocus==0) focus=NULL;
        /* An option menu copies its history item's label into the
           cascade gadget during layout. Keep the text for measurement. */
        if(items[i].kind!=COMBO251 && !form_caption251(f,i))
            return reject_form251(s,"disabled caption",i);
    }
    if(layout) {
        if(!group_sizes251(f)) {return reject_form251(s,"size groups",-1);}
        for(i=fields-1;i>=0;--i) if(items[i].kind==GRID251 && !arrange_grid251(f,i)) {
            return reject_form251(s,"grid",i);
        }
    }
    s->popup=popup;s->board=board;
    if(popup) {
        XtAddEventHandler(shell,KeyPressMask|ButtonPressMask,False,popup_event251,(XtPointer)s);
        XtVaSetValues(shell,XtNallowShellResize,True,NULL);
    } else {
    XtVaSetValues(board,XmNdefaultButton,f->widgets[def<0?cancel:def],
        XmNcancelButton,f->widgets[cancel],XmNinitialFocus,focus,NULL);
    XmAddWMProtocolCallback(shell,XInternAtom(display,"WM_DELETE_WINDOW",False),
        choose251,(XtPointer)&choices[cancel]);
    }
    if(layout) for(i=0;i<fields;i++) if(items[i].kind==BOOK251) {
        show_page251(f,i);
    }
    s->parent=parent;
    s->window=(!popup && layout && count)?layout[0].window:NULL;
    if(s->window) {
        struct widgetops251 *ops=s->window->ops;
        bind_widget251(board,ops,0,f);
        if(ops && ops->local && (!ops->op || !ops->op(ops->handle,ATTACHLOCAL251,NULL))) {return reject_form251(s,"local events after layout",i);}
        XtVaSetValues(shell,XtNallowShellResize,True,NULL);
    }
    if(popup && layout[count].ops && layout[count].ops->local) {
        struct widgetops251 *ops=layout[count].ops;
        s->popupOps=ops;
        bind_widget251(board,ops,1,f);
        if(!ops->op || !ops->op(ops->handle,ATTACHLOCAL251,NULL)) {return reject_form251(s,"window events",-1);}
    }
    if(viewport) {
        Dimension bw,bh;
        int across=count-fields,rows=1;
        XtVaSetValues(buttons,XmNbottomAttachment,XmATTACH_FORM,
            XmNleftAttachment,XmATTACH_FORM,XmNrightAttachment,XmATTACH_FORM,NULL);
        XtVaGetValues(buttons,XmNwidth,&bw,XmNheight,&bh,NULL);
        while(bw>sw-32 && rows<across && rows<SHRT_MAX) {
            ++rows;
            XtVaSetValues(buttons,XmNnumColumns,rows,NULL);
            XtVaGetValues(buttons,XmNwidth,&bw,XmNheight,&bh,NULL);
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
        XtVaSetValues(viewport,XmNbottomAttachment,XmATTACH_WIDGET,XmNbottomWidget,buttons,
            XmNbottomOffset,8,XmNwidth,width>sw-32?sw-32:width,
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
        if((v->width>0 || v->height>0) && !invoke_window251(s,WSIZE251)) { return reject_form251(s,"window size",-1); }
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
    if (width+16>sw || height+48>sh) { return reject_form251(s,"screen bounds",-1); }
    if(popup) place_popup251(shell,parent,layout[count].width,layout[count].height,width,height,sw,sh);
    else if(s->window) {
        if(!invoke_window251(s,WPLACE251)) {return reject_form251(s,"placement",-1);}
        if(!s->window->resizable)
            XtVaSetValues(shell,XtNminWidth,width,XtNmaxWidth,width,XtNminHeight,height,XtNmaxHeight,height,NULL);
    } else XtVaSetValues(shell,XtNx,(sw-width)/2,XtNy,(sh-height)/2,NULL);
    if (parent) XSetTransientForHint(display,XtWindow(shell),parent);
    if(!s->window || s->window->modal) {XtAddGrab(shell,True,False);s->grabbed=1;}
    {
        int show=1;
        struct localwindow251 *peer=s->window && s->window->ops?s->window->ops->local:NULL;
        for(;peer;peer=peer->next)
            if(!peer->disposed && !peer->child && !peer->visible) show=0;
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

int sst251_form_v32(unsigned long parent,const char *title,struct item251 *items,
                int fields,int count,int def,int cancel,change251 change,void *model,struct layout251 *layout) {
    int answer;
    struct form_session251 *s=make_form251(parent,title,items,fields,count,def,cancel,change,model,layout);
    if (!s) return -1;
    while (s->f.result==-2) {
        XtAppProcessEvent(ctx,XtIMAll);
        if(active251 && active251->popup) drain_form251();
    }
    answer=s->f.result;
    close_form251(s);
    return answer;
}

drop251 sst251_begin_form_v32(unsigned long parent,const char *title,struct item251 *items,
                int fields,int count,int def,int cancel,change251 change,void *model,finish251 done,struct layout251 *layout) {
    struct form_session251 *next;
    if (pending_prompt251 || !done) return NULL;
    if(active251 && (active251->popup || !layout || cancel!=-1 || fields!=count || !count)) return NULL;
    next=make_form251(parent,title,items,fields,count,def,cancel,change,model,layout);
    if (!next) return NULL;
    next->parent_session=active251;
    active251=next;
    live_form251=&active251->f;
    active251->finish=done;
    return drop_form251;
}

int sst251_form_v2(unsigned long p,const char *t,struct item251 *a,int n,int c,int d,int x,change251 cb,void *m) {
    return sst251_form_v32(p,t,a,n,c,d,x,cb,m,NULL);
}
drop251 sst251_begin_form_v2(unsigned long p,const char *t,struct item251 *a,int n,int c,int d,int x,change251 cb,void *m,finish251 done) {
    return sst251_begin_form_v32(p,t,a,n,c,d,x,cb,m,done,NULL);
}
