#include <string.h>
#include <unistd.h>
#include <stdlib.h>
#include <Xm/Xm.h>
#include <Xm/TextF.h>
#include <Xm/ArrowBG.h>
#include <Xm/Label.h>
#include <Xm/RowColumn.h>
#include <Xm/CascadeB.h>
#include <Xm/PushBG.h>
#include <Xm/ToggleBG.h>
#include <Xm/SeparatoG.h>
#include <Xm/Form.h>
#include <Xm/BulletinB.h>
#include "wrap251.h"
#include <X11/Shell.h>
#include <X11/keysym.h>
#include <stdio.h>
static Display *display;
#include "icon-pixmap251.h"
#include "native-cde-icon251.inc"
/* Reparenting an X window does not change its Xt widget hierarchy.
   Keep every interactive embedded root on the same VendorShell path as
   Calc's editor, including its Motif input-method and grab handling.
   Override redirection still keeps dtwm from framing embedded controls. */
static Widget embedded_shell251(const char *name,int width,int height,Boolean resize) {
    return XtVaAppCreateShell(name,"Office",topLevelShellWidgetClass,display,
        XtNoverrideRedirect,True,XtNallowShellResize,resize,
        XtNmappedWhenManaged,False,XtNwidth,width,XtNheight,height,NULL);
}
#include "native-scroll251.inc"
static XtAppContext ctx;
static int busy;
static int tracePointer251;
/* Motif selects key events again when it updates gadget handlers. Route
   both halves of a keystroke to the editor connection without translating
   the keycode or running a second set of toolbar bindings. */
#include "native-tool-help251.inc"
static void toolbar_key251(Widget w,XtPointer target,XEvent *event,Boolean *dispatch) {
    XEvent copy;
    Window parent=(Window)target;
    (void)w;
    if(event->type!=KeyPress && event->type!=KeyRelease) return;
    hide_help251();
    *dispatch=False;
    copy=*event;
    copy.xkey.window=parent;
    if(!XTranslateCoordinates(display,event->xkey.root,parent,event->xkey.x_root,
                              event->xkey.y_root,&copy.xkey.x,&copy.xkey.y,&copy.xkey.subwindow)
       || !XSendEvent(display,parent,False,event->type==KeyPress?KeyPressMask:KeyReleaseMask,&copy))
        fprintf(stderr,"Motif toolbar keyboard routing failed\n");
    XFlush(display);
}
static void toolbar_keys251(Widget board,Widget shell,Window parent) {
    watch_help251(board);
    XtInsertEventHandler(board,KeyPressMask|KeyReleaseMask,False,toolbar_key251,(XtPointer)parent,XtListHead);
    XtInsertEventHandler(shell,KeyPressMask|KeyReleaseMask,False,toolbar_key251,(XtPointer)parent,XtListHead);
}
static void panel_pointer251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    (void)data;
    (void)dispatch;
    fprintf(stderr,"pointer251 %s window=%lx widget=%s sensitive=%d button=%u state=%x\n",
            event->type==ButtonPress?"press":"release",event->xbutton.window,
            XtName(w),XtIsSensitive(w),event->xbutton.button,event->xbutton.state);
}
static void trace_panel251(Widget w) {
    XtInsertEventHandler(w,ButtonPressMask|ButtonReleaseMask,False,panel_pointer251,NULL,XtListHead);
}
/* Private SS2 regression channel. One fixed marker per menu transition.
   Never write typed characters, document names, menu text or event payloads. */
static int menuProbe251;
__attribute__((visibility("hidden")))
void native_menu_stage251(char stage) {
    if(menuProbe251) {
        char record[3]={'@',stage,'\n'};
        if(write(4,record,sizeof(record))!=sizeof(record)) {
            menuProbe251=0;
            fprintf(stderr,"Motif: menu probe write failed\n");
        }
    }
}
static void pane_posted251(Widget pane,XtPointer data,XtPointer call) {
    native_menu_stage251('M');
}
extern void native_activate(void *);
extern void native_fill(void *,void *);
extern void native_free(void *);
static void run(Widget w,XtPointer data,XtPointer unused) {native_menu_stage251('A');native_activate(data);}
static void release(Widget w,XtPointer data,XtPointer unused) {native_free(data);}
#include "native-menu251.inc"
static void fill(Widget w,XtPointer data,XtPointer unused) {
    Widget pane;
    Cardinal count;
    XtVaGetValues(w,XmNsubMenuId,&pane,NULL);
    forget_closed251(pane,NULL,NULL);
    clear_entries251(pane);
    XtVaGetValues(pane,XmNnumChildren,&count,NULL);
    native_menu_stage251('F');
    native_fill(data,pane);
    manage_entries251(pane,count);
    if(getenv("SST251_MENU_TRACE")) {
        XtVaGetValues(pane,XmNnumChildren,&count,NULL);
        fprintf(stderr,"menu cascade items=%u\n",(unsigned)count);
    }
}
extern void native_cascade_wake251(unsigned);
static void cascade_enter251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    int delay=0;
    unsigned char type=0;
    (void)data;
    (void)dispatch;
    if(event->type!=EnterNotify || !XtIsSensitive(w)) return;
    XtVaGetValues(XtParent(w),XmNrowColumnType,&type,NULL);
    if(type!=XmMENU_PULLDOWN) return;
    XtVaGetValues(w,XmNmappingDelay,&delay,NULL);
    /* Xt installs its timeout during this dispatch. Allow for rounding
       between the millisecond scheduler and the Xt wall clock. */
    if(delay>0) native_cascade_wake251((unsigned)delay+1U);
}
#define PANEL_EVENTS251 (XtIMXEvent|XtIMTimer)
/* Solaris libXm keeps the last text field in its screen GC state.
   An unrealized field can be destroyed without clearing that pointer.
   Keep the native resource probe alive until the display is retired. */
static Widget palette_shell251;
int native_pending(int fd,void *unused) {
    return display && !busy && (XtAppPending(ctx)&PANEL_EVENTS251);
}
#ifdef DIALOG_PLUGIN251
static void drain_form251(void);
static void close_metrics251(void);
#endif
static int opening_release251(void) {
    XEvent event;
    /* Inspect only the queue head. Never search past other input or
       wait for the keyboard when Xt is servicing a timer. */
    if(!opening_pane251 || !XEventsQueued(display,QueuedAlready)) return 0;
    XNextEvent(display,&event);
    if(event.type==KeyRelease) {
        int opener=opening_key251 && event.xkey.keycode==opening_key251;
        KeySym sym=opening_alt251 && !opener?XLookupKeysym(&event.xkey,0):NoSymbol;
        if(opener || sym==XK_Alt_L || sym==XK_Alt_R || sym==XK_Meta_L || sym==XK_Meta_R) {
            if(opener) opening_key251=0;
            else opening_alt251=0;
            if(!opening_key251 && !opening_alt251) opening_pane251=NULL;
            native_menu_stage251(opener?'I':'J');
            return 1;
        }
    }
    if(event.type==KeyPress || event.type==ButtonPress) opening_pane251=NULL;
    XPutBackEvent(display,&event);
    return 0;
}
int native_dispatch(int fd,void *unused) {
    if(!native_pending(fd,NULL)) return 0;
    busy=1;
    if(!opening_release251()) XtAppProcessEvent(ctx,PANEL_EVENTS251);
    drain_menus251();
    busy=0;
#ifdef DIALOG_PLUGIN251
    drain_form251();
#endif
    return 1;
}
int native_start(void) {
    static char name[]="soffice";
    char *argv[]={name,NULL};
    int argc=1;
    tracePointer251=getenv("SST251_POINTER_TRACE")!=NULL;
    menuProbe251=getenv("SST251_MENU_FD") && !strcmp(getenv("SST251_MENU_FD"),"4");
    native_menu_stage251('R');
    XtToolkitInitialize();
    ctx=XtCreateApplicationContext();
    display=XtOpenDisplay(ctx,NULL,name,"Office",NULL,0,&argc,argv);
    return display ? ConnectionNumber(display) : -1;
}
void native_stop(void) {
    hide_help251();
    native_help_wake251(0);
    native_cascade_wake251(0);
    while(scrolls) drop_scroll(&scrolls);
    finish_icons251();
    detach_palettes251();
#ifdef DIALOG_PLUGIN251
    close_metrics251();
#endif
    if(palette_shell251) {
        XtDestroyWidget(palette_shell251);
        palette_shell251=NULL;
    }
    if(display) XtCloseDisplay(display);
    memset(cde_icons251,0,sizeof(cde_icons251));
    display=NULL;
    if(ctx) XtDestroyApplicationContext(ctx);
    ctx=NULL;
}
static void destroy_toolbar251(Widget owner,XtPointer data,XtPointer call) {
    (void)owner;
    (void)call;
    XtDestroyWidget((Widget)data);
}
void *native_create(unsigned width,void **menu,void **tools) {
    Widget shell=embedded_shell251("office",width,64,True);
    /* XmForm can restore its key handlers when the menu changes focus.
       Keep that form out of the X ancestry of the passive tool gadgets. */
    Widget toolbar=embedded_shell251("toolbar",width,32,True);
    Widget form=XtVaCreateManagedWidget("panel",xmFormWidgetClass,shell,NULL);
    XtAddCallback(shell,XmNdestroyCallback,destroy_toolbar251,(XtPointer)toolbar);
    *menu=XtVaCreateManagedWidget("menu",xmRowColumnWidgetClass,form,
        XmNrowColumnType,XmMENU_BAR,XmNtopAttachment,XmATTACH_FORM,
        XmNleftAttachment,XmATTACH_FORM,XmNrightAttachment,XmATTACH_FORM,NULL);
    *tools=XtVaCreateManagedWidget("tools",xmBulletinBoardWidgetClass,toolbar,
        XmNtraversalOn,False,
        XmNresizePolicy,XmRESIZE_NONE,XmNmarginWidth,0,XmNmarginHeight,0,XmNshadowThickness,0,NULL);
    return shell;
}
/* Read the current Motif dimensions on each layout. The scratch space
   belongs to this invocation, including when Xt re-enters a callback. */
__attribute__((visibility("hidden")))
void native_tool_state251(void *button,int enabled,int down) {
    Widget w=(Widget)button;
    /* Solaris Motif remeasures an insensitive gadget with no alternate
       pixmap as an empty label. Keep the icon, remove the raised border
       and change sensitivity together, without moving adjacent tools. */
    Boolean local=XtIsSensitive(w);
    /* Ancestor sensitivity masks a still-enabled child. Read its own
       flag before skipping a disable while the whole bar is inactive. */
    if(!local && !XtIsSensitive(XtParent(w)))
        XtVaGetValues(w,XmNsensitive,&local,NULL);
    if(!!local!=!!enabled)
        XtVaSetValues(w,XmNsensitive,enabled?True:False,
                      XmNshadowThickness,enabled?1:0,NULL);
    if(XmIsToggleButtonGadget(w) && !!XmToggleButtonGadgetGetState(w)!=!!down)
        XmToggleButtonGadgetSetState(w,down?True:False,False);
}
struct toolbar_layout251 {
    WidgetList kids;
    Cardinal count;
    struct slot251 *slots,local[48];
};
static void measure_tools251(Widget box,struct toolbar_layout251 *layout) {
    Cardinal i;
    Arg query[3];
    Dimension w,h;
    XtPointer tag;
    XtVaGetValues(box,XmNchildren,&layout->kids,XmNnumChildren,&layout->count,NULL);
    layout->slots=layout->count<=XtNumber(layout->local) ? layout->local :
        (struct slot251*)XtCalloc(layout->count,sizeof(struct slot251));
    XtSetArg(query[0],XmNwidth,&w);
    XtSetArg(query[1],XmNheight,&h);
    XtSetArg(query[2],XmNuserData,&tag);
    for(i=0;i<layout->count;++i) {
        struct slot251 *slot=layout->slots+i;
        XtGetValues(layout->kids[i],query,XtNumber(query));
        slot->width=w;
        slot->height=h;
        slot->boundary=(int)(long)tag;
    }
}
static void free_layout251(struct toolbar_layout251 *layout) {
    if(layout->slots!=layout->local) XtFree((char*)layout->slots);
}
static void position_tools251(struct toolbar_layout251 *layout) {
    Cardinal i;
    Position x,y;
    Arg query[2],move[2];
    Boolean managed=layout->count && XtIsManaged(layout->kids[0]);
    XtSetArg(query[0],XmNx,&x);
    XtSetArg(query[1],XmNy,&y);
    for(i=0;i<layout->count;++i) {
        struct slot251 *slot=layout->slots+i;
        Widget kid=layout->kids[i];
        if(managed) {
            /* Compare after shell geometry negotiation, never against a
               cached position from the previous resize. */
            XtGetValues(kid,query,XtNumber(query));
            if(x==slot->x+2 && y==slot->y+2) continue;
        }
        XtSetArg(move[0],XmNx,slot->x+2);
        XtSetArg(move[1],XmNy,slot->y+2);
        XtSetValues(kid,move,XtNumber(move));
    }
    free_layout251(layout);
    if(layout->count && !managed) XtManageChildren(layout->kids,layout->count);
}
extern void native_command251(void *,const char *,void *);
extern void native_release_tools251(void *);
/* Keep optional icon storage proportional to the open bar. The source
   bytes and dispatch URL in the generated catalog have static lifetime. */
struct extra_icon251 {
    struct extra_icon251 *next;
    const unsigned char *packed;
    Pixmap pix;
};
struct toolbar251 {
    struct extra_icon251 *extra;
    Widget search,matchCase,matchDiacritics,formatted;
    Widget parent;
    void *owner;
    struct tool_palette251 *palette;
};
static void drop_tools251(Widget w,XtPointer data,XtPointer unused) {
    struct toolbar251 *t=(struct toolbar251*)data;
    if(t->extra) {
        struct tool_palette251 *p=palettes251;
        while(p && p!=t->palette) p=p->next;
        while(t->extra) {
            struct extra_icon251 *entry=t->extra;
            t->extra=entry->next;
            if(p) XFreePixmap(display,entry->pix);
            XtFree((char*)entry);
        }
    }
    release_palette251(t->palette);
    native_release_tools251(t->owner);
    XtFree((char*)t);
}
static int search_tool251(struct toolbar251*,const char*,XtPointer);
static void run_tool251(Widget w,XtPointer data,XtPointer unused) {
    struct toolbar251 *t=NULL;
    XtVaGetValues(XtParent(w),XmNuserData,&t,NULL);
    /* Xt toggles before notification. The editor owns the value, including
       radio commands and operations rejected by a protected document. */
    if(XmIsToggleButtonGadget(w))
        XmToggleButtonGadgetSetState(w,!XmToggleButtonGadgetGetState(w),False);
    if(t && !search_tool251(t,(const char*)data,unused))
        native_command251(t->owner,(const char*)data,w);
}
__attribute__((visibility("hidden")))
void *native_tools251(Widget parent,void *owner) {
    struct toolbar251 *t=(struct toolbar251*)XtCalloc(1,sizeof(*t));
    t->parent=parent;
    t->owner=owner;
    XtVaSetValues(parent,XmNuserData,(XtPointer)t,NULL);
    XtAddCallback(parent,XmNdestroyCallback,drop_tools251,(XtPointer)t);
    t->palette=acquire_palette251(parent);
    return t->palette ? t : NULL;
}
static void *tool_widget251(struct toolbar251 *t,const char *label,int boundary,Pixmap pix,
                           const char *command,int toggle) {
    XmString text;
    Widget w;
    if(!pix) return 0;
    text=XmStringCreateLocalized((char*)label);
    w=XtVaCreateWidget("tool",toggle?xmToggleButtonGadgetClass:xmPushButtonGadgetClass,t->parent,
        XmNlabelType,XmPIXMAP,XmNlabelPixmap,pix,XmNlabelInsensitivePixmap,pix,
        XmNuserData,(XtPointer)(long)boundary,XmNlabelString,text,
        XmNrecomputeSize,False,XmNwidth,26,XmNheight,22,
        XmNmarginWidth,3,XmNmarginHeight,1,XmNhighlightThickness,1,XmNshadowThickness,1,NULL);
    XmStringFree(text);
    if(toggle) XtVaSetValues(w,XmNindicatorOn,False,XmNfillOnSelect,True,
                             XmNselectPixmap,pix,XmNselectInsensitivePixmap,pix,
                             XmNmarginLeft,0,XmNmarginRight,0,XmNspacing,0,NULL);
    XtAddCallback(w,toggle?XmNvalueChangedCallback:XmNactivateCallback,run_tool251,(XtPointer)command);
    return w;
}
void *native_tool(void *handle,const char *label,int boundary,int id,const char *command,int toggle) {
    struct toolbar251 *t=(struct toolbar251*)handle;
    return tool_widget251(t,label,boundary,icon251(t->palette,id),command,toggle);
}
__attribute__((visibility("hidden")))
void *native_extra_tool251(void *handle,const char *label,int boundary,const unsigned char *packed,
                           const char *command,int toggle) {
    struct toolbar251 *t=(struct toolbar251*)handle;
    struct extra_icon251 *entry;
    if(!t || !packed || !t->palette) return NULL;
    for(entry=t->extra;entry && entry->packed!=packed;entry=entry->next) {}
    if(!entry) {
        Pixmap pix=upload_icon251(t->palette,packed);
        if(!pix) return NULL;
        entry=(struct extra_icon251*)XtCalloc(1,sizeof(*entry));
        entry->packed=packed;
        entry->pix=pix;
        entry->next=t->extra;
        t->extra=entry;
    }
    return tool_widget251(t,label,boundary,entry->pix,command,toggle);
}
extern __attribute__((visibility("hidden")))
int native_entry251(void*,const char*,const char*,unsigned);
__attribute__((visibility("hidden")))
void native_field_state251(void *field,int enabled,const char *value) {
    Widget w=(Widget)field;
    XtSetSensitive(w,enabled?True:False);
    if(XmIsTextField(w)) {
        char *old=XmTextFieldGetString(w);
        if(!old || strcmp(old,value)) XmTextFieldSetString(w,(char*)value);
        if(old) XtFree(old);
    } else {
        XmString text=XmStringCreateLocalized((char*)value);
        XtVaSetValues(w,XmNlabelString,text,NULL);
        XmStringFree(text);
    }
}
/* Negative boundary binds an arrow to its preceding action even in
   a separator group wider than the current window. */
__attribute__((visibility("hidden")))
void *native_split251(void *handle,const char *command) {
    struct toolbar251 *t=(struct toolbar251*)handle;
    /* A separate arrow window intercepts editor keys when a dismissed
       menu leaves the pointer over the split. Use the same X window and
       toolbar_key251 routing as the adjoining button. */
    Widget arrow=XtVaCreateWidget("choices",xmArrowButtonGadgetClass,t->parent,
        XmNuserData,(XtPointer)(long)-1,XmNarrowDirection,XmARROW_DOWN,
        XmNwidth,15,XmNheight,22,XmNshadowThickness,1,XmNhighlightThickness,1,NULL);
    if(arrow) XtAddCallback(arrow,XmNactivateCallback,run_tool251,(XtPointer)command);
    return arrow;
}
static void entry_submit251(struct toolbar251 *t,Widget field,const char *command,unsigned options) {
    char *text=XmTextFieldGetString(field);
    if(text && *text && !native_entry251(t->owner,command,text,options))
        fprintf(stderr,"Motif: rejected field command %s\n",command);
    if(text) XtFree(text);
}
static int search_tool251(struct toolbar251 *t,const char *command,XtPointer data) {
    XmAnyCallbackStruct *call=(XmAnyCallbackStruct*)data;
    unsigned options=0;
    if(!t->search || (strcmp(command,".uno:FindText") && strcmp(command,".uno:UpSearch")
        && strcmp(command,".uno:DownSearch") && strcmp(command,".uno:FindAll"))) return 0;
    if(t->matchCase && XmToggleButtonGadgetGetState(t->matchCase)) options|=1;
    if(t->matchDiacritics && XmToggleButtonGadgetGetState(t->matchDiacritics)) options|=2;
    if(t->formatted && XmToggleButtonGadgetGetState(t->formatted)) options|=4;
    if(call && call->event && call->event->type==KeyPress &&
       (call->event->xkey.state&ShiftMask) && !strcmp(command,".uno:FindText")) options|=8;
    entry_submit251(t,t->search,command,options);
    return 1;
}
static void exclude_record251(Widget w,XtPointer command,XtPointer data) {
    struct toolbar251 *t=NULL;
    Boolean proposed=XmToggleButtonGadgetGetState(w);
    XtVaGetValues(XtParent(w),XmNuserData,&t,NULL);
    XmToggleButtonGadgetSetState(w,!proposed,False);
    if(!t || !native_entry251(t->owner,(const char*)command,proposed?"1":"0",0))
        fprintf(stderr,"Motif: rejected mail merge exclusion\n");
}
static void submit_tool251(Widget w,XtPointer command,XtPointer data) {
    struct toolbar251 *t=NULL;
    XtVaGetValues(XtParent(w),XmNuserData,&t,NULL);
    if(t && !search_tool251(t,(const char*)command,data))
        entry_submit251(t,w,(const char*)command,0);
}
static void find_key251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    struct toolbar251 *t=(struct toolbar251*)data;
    if(event->type!=KeyPress || XLookupKeysym(&event->xkey,0)!=XK_Escape) return;
    *dispatch=False;
    native_command251(t->owner,".uno:ExitSearch",w);
}
static void focus_tool251(Widget w,XtPointer data,XEvent *event,Boolean *dispatch) {
    if(event->type==ButtonPress && XtIsRealized(w))
        XSetInputFocus(display,XtWindow(w),RevertToParent,event->xbutton.time);
}
/* Text-labelled commands in the packaged toolbars. Entry fields and
   media controls must be constructed by their own controllers. */
__attribute__((visibility("hidden")))
void *native_named_tool251(void *handle,const char *label,int boundary,const char *command,int toggle) {
    struct toolbar251 *t=(struct toolbar251*)handle;
    Widget w;
    XmString text;
    Widget *local=NULL;
    int search=!strcmp(command,".uno:FindText");
    int record=!strcmp(command,".uno:MailMergeCurrentEntry") || !strcmp(command,".uno:AbsoluteRecord");
    if(search || record || !strcmp(command,".uno:JumpToSpecificPage") || !strcmp(command,".uno:ScalingFactor")) {
        w=XtVaCreateWidget(search?"findText":"numeric",xmTextFieldWidgetClass,t->parent,
            XmNuserData,(XtPointer)(long)boundary,XmNcolumns,search?20:record?10:5,
            XmNmaxLength,search?65535:record?10:5,XmNmarginHeight,1,XmNhighlightThickness,1,NULL);
        if(search) {
            t->search=w;
            XtInsertEventHandler(w,KeyPressMask,False,find_key251,t,XtListHead);
        }
        XtAddCallback(w,XmNactivateCallback,submit_tool251,(XtPointer)command);
        XtAddEventHandler(w,ButtonPressMask,False,focus_tool251,NULL);
        return w;
    }
    if(!strcmp(command,".uno:SearchLabel") || !strcmp(command,".uno:RecText")
       || !strcmp(command,".uno:RecFromText") || !strcmp(command,".uno:RecTotal")
       || !strcmp(command,".uno:BorderDialog-label") || !strcmp(command,".uno:FormatArea-label")
       || !strcmp(command,".uno:FormatLine-label")) {
        int total=!strcmp(command,".uno:RecTotal");
        text=XmStringCreateLocalized(total?"0000000000":(char*)label);
        w=XtVaCreateWidget("toolLabel",xmLabelWidgetClass,t->parent,
            XmNuserData,(XtPointer)(long)boundary,XmNlabelString,text,XmNmarginHeight,1,NULL);
        XmStringFree(text);
        if(total) {
            text=XmStringCreateLocalized("?");
            XtVaSetValues(w,XmNrecomputeSize,False,XmNlabelString,text,NULL);
            XmStringFree(text);
        }
        return w;
    }
    if(!strcmp(command,".uno:MailMergeExcludeEntry")) {
        text=XmStringCreateLocalized((char*)label);
        w=XtVaCreateWidget("excludeRecord",xmToggleButtonGadgetClass,t->parent,
            XmNuserData,(XtPointer)(long)boundary,XmNlabelString,text,XmNmarginHeight,1,NULL);
        XmStringFree(text);
        XtAddCallback(w,XmNvalueChangedCallback,exclude_record251,(XtPointer)command);
        return w;
    }
    if(!strcmp(command,".uno:MatchCase")) local=&t->matchCase;
    else if(!strcmp(command,".uno:MatchDiacritics")) local=&t->matchDiacritics;
    else if(!strcmp(command,".uno:SearchFormattedDisplayString")) local=&t->formatted;
    if(local || !strcmp(command,".uno:AlignOnPage"))
        toggle=1;
    else if(strcmp(command,".uno:AVMediaToolBox") && strcmp(command,".uno:FindAll") && strcmp(command,".uno:ClassificationApply")
            && strcmp(command,".uno:ClassificationDialog")
            && strcmp(command,".uno:ParagraphClassificationDialog") && strcmp(command,".uno:FormFilterExit")) {
        fprintf(stderr,"Motif: missing toolbar controller %s\n",command);
        return NULL;
    }
    text=XmStringCreateLocalized((char*)label);
    w=XtVaCreateWidget("namedTool",toggle?xmToggleButtonGadgetClass:xmPushButtonGadgetClass,t->parent,
        XmNuserData,(XtPointer)(long)boundary,XmNlabelString,text,
        XmNmarginWidth,3,XmNmarginHeight,1,XmNhighlightThickness,1,XmNshadowThickness,1,NULL);
    XmStringFree(text);
    if(local) *local=w;
    else XtAddCallback(w,toggle?XmNvalueChangedCallback:XmNactivateCallback,run_tool251,(XtPointer)command);
    return w;
}
/* Preserve Find state only across a rebuild of the same frame's panel.
   An editor click must retain focus when an unrelated toolbar changes. */
__attribute__((visibility("hidden")))
void native_rebind_find251(Widget oldBoard,Widget newBoard,Window parent) {
    struct toolbar251 *old=NULL,*now=NULL;
    Window focus;
    int revert;
    XtVaGetValues(newBoard,XmNuserData,&now,NULL);
    if(oldBoard) XtVaGetValues(oldBoard,XmNuserData,&old,NULL);
    if(!now || (!now->search && (!old || !old->search))) return;
    if(old && old->search) {
        if(now->search) {
            char *value=XmTextFieldGetString(old->search);
            Widget from[3]={old->matchCase,old->matchDiacritics,old->formatted};
            Widget to[3]={now->matchCase,now->matchDiacritics,now->formatted};
            int i;
            if(value) {
                XmTextFieldSetString(now->search,value);
                XmTextFieldSetInsertionPosition(now->search,XmTextFieldGetInsertionPosition(old->search));
                XtFree(value);
            }
            for(i=0;i<3;i++)
                if(from[i] && to[i])
                    XmToggleButtonGadgetSetState(to[i],XmToggleButtonGadgetGetState(from[i]),False);
        }
        XGetInputFocus(display,&focus,&revert);
        if(focus!=XtWindow(old->search)) return;
        if(!now->search) {
            XSetInputFocus(display,parent,RevertToParent,CurrentTime);
            return;
        }
    }
    if(old && old->search && now->search && XtIsRealized(now->search))
        XSetInputFocus(display,XtWindow(now->search),RevertToParent,CurrentTime);
}
__attribute__((visibility("hidden")))
int native_focus_find251(Widget board,const char *selection) {
    struct toolbar251 *t=NULL;
    XWindowAttributes attrs;
    XtVaGetValues(board,XmNuserData,&t,NULL);
    if(!t || !t->search || !XtIsRealized(t->search) ||
       !XGetWindowAttributes(display,XtWindow(t->search),&attrs) || attrs.map_state!=IsViewable)
        return 0;
    if(selection && *selection) XmTextFieldSetString(t->search,(char*)selection);
    XSetInputFocus(display,XtWindow(t->search),RevertToParent,CurrentTime);
    XmTextFieldSetSelection(t->search,0,XmTextFieldGetLastPosition(t->search),XtLastTimestampProcessed(display));
    return 1;
}
int native_place(Widget shell,Window parent,int x,int y,unsigned width,Widget menu,Widget tools) {
    struct toolbar_layout251 layout;
    Widget toolbar=XtParent(tools);
    Dimension menuHeight;
    int height;
    finish_icons251();
    if(!XtIsRealized(shell)) {
        WidgetList headings;
        Cardinal count;
        /* populate() omits top-level separators. Only the bar is ready
           here. Pulldowns and popups use manage_entries251 on demand. */
        XtVaGetValues(menu,XmNchildren,&headings,XmNnumChildren,&count,NULL);
        if(tracePointer251) {
            Cardinal i;
            trace_panel251(tools);
            for(i=0;i<count;i++) trace_panel251(headings[i]);
        }
        if(count) XtManageChildren(headings,count);
    }
    measure_tools251(tools,&layout);
    height=layout.count ? wrap251(layout.slots,layout.count,width>4 ? width-4:1)+4 : 0;
    /* The menu's geometry changes when the shell is realized. Measure
       the toolbar origin after Motif lays out the parent and the menu. */
    XtVaSetValues(shell,XtNwidth,width,NULL);
    if(!XtIsRealized(shell)) {
        XtRealizeWidget(shell);
        XReparentWindow(display,XtWindow(shell),parent,x,y);
    }
    XtVaGetValues(menu,XmNheight,&menuHeight,NULL);
    XtVaSetValues(shell,XtNheight,menuHeight,NULL);
    XMoveResizeWindow(display,XtWindow(shell),x,y,width,menuHeight);
    if(!height) {
        free_layout251(&layout);
        if(XtIsRealized(toolbar)) XtUnmapWidget(toolbar);
        XtMapWidget(shell);
        XFlush(display);
        return menuHeight;
    }
    XtVaSetValues(toolbar,XtNwidth,width,XtNheight,height,NULL);
    if(!XtIsRealized(toolbar)) {
        toolbar_keys251(tools,toolbar,parent);
        XtRealizeWidget(toolbar);
        XReparentWindow(display,XtWindow(toolbar),parent,x,y+menuHeight);
    }
    position_tools251(&layout);
    XMoveResizeWindow(display,XtWindow(toolbar),x,y+menuHeight,width,height);
    XtMapWidget(shell);
    XtMapWidget(toolbar);
    fprintf(stderr,"toolbar y=%d height=%d menu=%d\n",y+menuHeight,height,menuHeight);
    XFlush(display);
    return height+menuHeight;
}
void native_destroy(Widget shell) {
    native_menu_stage251('T');
    finish_icons251();
    XtDestroyWidget(shell);
}
void native_add(Widget parent,const char *label,int cascade,int enabled,int kind,int checked,unsigned mnemonic,const char *shortcut,void *data) {
    Widget w;
    Arg args[6];
    Cardinal n=0;
    XmString text,acc=NULL;
    if(!label) {XtCreateWidget("sep",xmSeparatorGadgetClass,parent,NULL,0); return;}
    text=XmStringCreateLocalized((char*)label);
    XtSetArg(args[n],XmNlabelString,text); ++n;
    XtSetArg(args[n],XmNsensitive,enabled ? True : False); ++n;
    if(mnemonic) {
        XtSetArg(args[n],XmNmnemonic,(KeySym)mnemonic); ++n;
    }
    /* Display the binding without installing a second shortcut grab. */
    if(!cascade && shortcut && *shortcut) {
        acc=XmStringCreateLocalized((char*)shortcut);
        XtSetArg(args[n],XmNacceleratorText,acc); ++n;
    }
    if(cascade) {
        Widget pane=enabled?XmCreatePulldownMenu(parent,"sub",NULL,0):NULL;
        XtSetArg(args[n],XmNsubMenuId,pane); ++n;
        w=XtCreateWidget("menu",xmCascadeButtonWidgetClass,parent,args,n);
        if(pane) {
            if(menuProbe251) XtAddCallback(pane,XmNmapCallback,pane_posted251,NULL);
            XtAddCallback(pane,XmNunmapCallback,queue_closed251,NULL);
            XtAddCallback(pane,XmNdestroyCallback,forget_closed251,NULL);
            XtAddCallback(w,XmNcascadingCallback,fill,(XtPointer)data);
            XtInsertEventHandler(w,EnterWindowMask,False,cascade_enter251,NULL,XtListTail);
        }
    } else if(kind) {
        XtSetArg(args[n],XmNset,checked ? True : False); ++n;
        XtSetArg(args[n],XmNindicatorType,kind==2 ? XmONE_OF_MANY : XmN_OF_MANY); ++n;
        w=XtCreateWidget("choice",xmToggleButtonGadgetClass,parent,args,n);
        if(enabled) XtAddCallback(w,XmNvalueChangedCallback,run,(XtPointer)data);
    } else {
        w=XtCreateWidget("button",xmPushButtonGadgetClass,parent,args,n);
        if(enabled) XtAddCallback(w,XmNactivateCallback,run,(XtPointer)data);
    }
    if(data) XtAddCallback(w,XmNdestroyCallback,release,(XtPointer)data);
    if(acc) XmStringFree(acc);
    XmStringFree(text);
}
/* Synchronous context menus share the lazy cascade callbacks above. */
static void context_unmap251(Widget pane,XtPointer data,XtPointer event) {
    *(int *)data=1;
}
int native_context251(Window parent,int x,int y,void *menu,void (*populate)(void*,void*)) {
    Widget shell,anchor,pane;
    Window child,root;
    int xx,yy,closed=0;
    Cardinal count=0;
    XButtonEvent event;
    if(!display || !ctx || !parent) return -1;
    root=DefaultRootWindow(display);
    if(!XTranslateCoordinates(display,parent,root,x,y,&xx,&yy,&child)) return -1;
    shell=XtVaAppCreateShell("context","Office",overrideShellWidgetClass,display,
        XtNmappedWhenManaged,False,XtNwidth,1,XtNheight,1,NULL);
    anchor=XtVaCreateManagedWidget("anchor",xmRowColumnWidgetClass,shell,NULL);
    XtRealizeWidget(shell);
    pane=XmCreatePopupMenu(anchor,"context",NULL,0);
    populate(menu,pane);
    manage_entries251(pane,0);
    XtVaGetValues(pane,XmNnumChildren,&count,NULL);
    if(!count) { XtDestroyWidget(shell);return -1; }
    memset(&event,0,sizeof(event));
    event.type=ButtonPress;event.button=Button3;event.display=display;
    event.window=XtWindow(anchor);event.root=root;event.x_root=xx;event.y_root=yy;
    event.time=XtLastTimestampProcessed(display);
    XtAddCallback(pane,XmNunmapCallback,context_unmap251,(XtPointer)&closed);
    XmMenuPosition(pane,&event);
    XtManageChild(pane);
    while(!closed && XtIsManaged(pane)) XtAppProcessEvent(ctx,XtIMAll);
    XtRemoveCallback(pane,XmNunmapCallback,context_unmap251,(XtPointer)&closed);
    XtDestroyWidget(shell);
    return closed?0:-1;
}
/* Snapshot the location before activating the File menu. Opening a
   controller can change the toolbar, retiring the original Xt widget. */
__attribute__((visibility("hidden")))
unsigned long native_tool_anchor251(void *anchor,int *x,int *y) {
    Widget w=(Widget)anchor;
    Position left=0,top=0;
    Dimension height=0;
    if(!w || !XtIsRealized(XtParent(w))) return 0;
    XtVaGetValues(w,XmNx,&left,XmNy,&top,XmNheight,&height,NULL);
    *x=left;
    *y=top+height;
    return XtWindow(XtParent(w));
}
/* Toolbar controllers use the same posting and cancellation lifecycle
   as context menus. A selection is a pointer into immutable panel data.
   Do not dispatch inside Xt or keep a pointer to a toolbar after unmap. */
struct palette_pick251 { const char *rows,*selection; };
static void pick_tool251(Widget w,XtPointer data,XtPointer call) {
    struct palette_pick251 *pick=(struct palette_pick251*)data;
    XtVaGetValues(w,XmNuserData,&pick->selection,NULL);
}
static void populate_tools251(void *data,void *target) {
    struct palette_pick251 *pick=(struct palette_pick251*)data;
    const char *row=pick->rows;
    Widget pane=(Widget)target;
    int count=0;
    while(*row) {
        Widget button;
        const char *label;
        XmString text;
        if(*row=='|') {
            ++row;
            if(count) {
                XtCreateWidget("sep",xmSeparatorGadgetClass,pane,NULL,0);
                ++count;
            }
        }
        label=row+strlen(row)+1;
        text=XmStringCreateLocalized((char*)label);
        button=XtVaCreateWidget("toolChoice",xmPushButtonGadgetClass,pane,
            XmNlabelString,text,XmNuserData,(XtPointer)row,NULL);
        XmStringFree(text);
        if(*row=='!') XtSetSensitive(button,False);
        else XtAddCallback(button,XmNactivateCallback,pick_tool251,(XtPointer)pick);
        ++count;
        row=label+strlen(label)+1;
    }
    /* Let Motif measure the active CDE font and separator heights.
       Keep related rows together when one column fits the screen. */
    if(count>1) {
        Cardinal i,n=0;
        WidgetList children=NULL;
        unsigned height=0;
        int usable=HeightOfScreen(XtScreen(pane))-32;
        XtVaGetValues(pane,XmNchildren,&children,XmNnumChildren,&n,NULL);
        for(i=0;i<n;++i) {
            Dimension h=0;
            XtVaGetValues(children[i],XmNheight,&h,NULL);
            height+=h;
        }
        if(usable>0 && height>(unsigned)usable) {
            int columns=1+(height-1)/usable;
            XtVaSetValues(pane,XmNpacking,XmPACK_COLUMN,
                          XmNnumColumns,columns<count?columns:count,NULL);
        }
    }
}
__attribute__((visibility("hidden")))
int native_palette251(void *anchor,const char *rows,const char **selected) {
    Widget button=(Widget)anchor;
    Position x=0,y=0;
    Dimension h=0;
    struct palette_pick251 pick={rows,NULL};
    int status;
    XtVaGetValues(button,XmNx,&x,XmNy,&y,XmNheight,&h,NULL);
    status=native_context251(XtWindow(XtParent(button)),x,y+h,&pick,populate_tools251);
    *selected=pick.selection;
    return status;
}
int native_focus(Widget menu, XKeyEvent *key) {
    XEvent event;
    WidgetList buttons;
    Cardinal count,i;
    KeySym wanted=NoSymbol;
    int trace=getenv("SST251_MENU_TRACE")!=NULL;
    native_menu_stage251('H');
    if(trace) fprintf(stderr,"menu focus state=%x mapped=%d\n",key->state,XtIsRealized(menu));
    if(!XtIsRealized(menu)) return 0;
    if(key->state & Mod1Mask) {
        wanted=XLookupKeysym(key,0);
        if(wanted>='A' && wanted<='Z') wanted+='a'-'A';
        if(wanted<'a' || wanted>'z') return 0;
    }
    XtVaGetValues(menu,XmNchildren,&buttons,XmNnumChildren,&count,NULL);
    for(i=0;i<count;i++) {
        Widget child=buttons[i];
        if(!XtIsManaged(child) || !XtIsSensitive(child) || !XmIsCascadeButton(child)) continue;
        if(wanted!=NoSymbol) {
            KeySym sym=NoSymbol;
            XtVaGetValues(child,XmNmnemonic,&sym,NULL);
            if(sym>='A' && sym<='Z') sym+='a'-'A';
            if(sym!=wanted) continue;
        }
        memset(&event,0,sizeof(event));
        event.xkey=*key;
        event.xkey.display=display;
        event.xkey.window=XtWindow(child);
        event.xkey.subwindow=None;
        event.xkey.serial=LastKnownRequestProcessed(display);
        /* The reparented Xt shell has no traversal focus. Invoke the
           native cascade's press/release actions locally, without sending
           pointer events to the X server or moving the user's pointer. */
        if(trace) fprintf(stderr,"menu select index=%u\n",(unsigned)i);
        {
            Dimension width,height;
            Position rx,ry;
            XtVaGetValues(child,XmNwidth,&width,XmNheight,&height,NULL);
            XtTranslateCoords(child,width/2,height/2,&rx,&ry);
            event.xbutton.type=ButtonPress;
            event.xbutton.x=width/2;
            event.xbutton.y=height/2;
            event.xbutton.x_root=rx;
            event.xbutton.y_root=ry;
            event.xbutton.button=Button1;
            event.xbutton.state=0;
            event.xbutton.same_screen=True;
            /* Record before posting so a synchronous unmap cancels it. */
            XtVaGetValues(child,XmNsubMenuId,&opening_pane251,NULL);
            opening_key251=key->keycode;
            opening_alt251=(key->state & Mod1Mask)!=0;
            native_menu_stage251('S');
            XtCallActionProc(child,"MenuBarSelect",&event,NULL,0);
            event.xbutton.type=ButtonRelease;
            event.xbutton.state=Button1Mask;
            XtCallActionProc(child,"DoSelect",&event,NULL,0);
            native_menu_stage251('D');
        }
        XFlush(display);
        return 1;
    }
    return 0;
}

void *native_strip(void **box) {
    Widget shell=embedded_shell251("drawing",32,400,True);
    *box=XtVaCreateManagedWidget("drawingTools",xmBulletinBoardWidgetClass,shell,
        XmNtraversalOn,False,
        XmNresizePolicy,XmRESIZE_NONE,XmNmarginWidth,0,XmNmarginHeight,0,
        XmNshadowThickness,0,NULL);
    return shell;
}
int native_dock(Widget shell,Widget box,Window parent,int x,int y,int width,int height) {
    struct toolbar_layout251 layout;
    int w;
    if(height<40 || width<80) {
        if(XtIsRealized(shell)) XtUnmapWidget(shell);
        return 0;
    }
    measure_tools251(box,&layout);
    w=vertical251(layout.slots,layout.count,height-4)+4;
    if(w>width-48) {
        free_layout251(&layout);
        if(XtIsRealized(shell)) XtUnmapWidget(shell);
        return 0;
    }
    XtVaSetValues(shell,XtNwidth,w,XtNheight,height,NULL);
    if(!XtIsRealized(shell)) {
        if(tracePointer251) trace_panel251(box);
        toolbar_keys251(box,shell,parent);
        XtRealizeWidget(shell);
        XReparentWindow(display,XtWindow(shell),parent,x,y);
    }
    position_tools251(&layout);
    XMoveResizeWindow(display,XtWindow(shell),x,y,w,height);
    XtMapWidget(shell);
    XFlush(display);
    return w;
}

#include "palette251.h"
/* Get the actual X pixel roles from CDE instead of an office color scheme. */
int native_palette(unsigned *out) {
    static unsigned palette[7];
    if(!display) return 0;
    if(!palette_shell251) {
        Widget shell=XtVaAppCreateShell("office","Office",overrideShellWidgetClass,display,NULL);
        Widget panel=XtVaCreateWidget("panel",xmFormWidgetClass,shell,NULL);
        Widget field=XtVaCreateWidget("field",xmTextFieldWidgetClass,panel,NULL);
        XColor colors[7];
        Colormap cmap;
        unsigned i;
        XtVaGetValues(panel,XmNbackground,&colors[0].pixel,XmNforeground,&colors[1].pixel,
            XmNtopShadowColor,&colors[2].pixel,XmNbottomShadowColor,&colors[3].pixel,
            XmNhighlightColor,&colors[4].pixel,XmNcolormap,&cmap,NULL);
        XtVaGetValues(field,XmNbackground,&colors[5].pixel,XmNforeground,&colors[6].pixel,NULL);
        XQueryColors(display,cmap,colors,7);
        for(i=0;i<7;++i)
            palette[i]=ui_color251(colors[i].red>>8,colors[i].green>>8,colors[i].blue>>8);
        palette_shell251=shell;
        fprintf(stderr,"CDE face=%06x text=%06x field=%06x ink=%06x\n",
            palette[0],palette[1],palette[5],palette[6]);
    }
    if(palette[0]==palette[1] || palette[5]==palette[6]) return 0;
    memcpy(out,palette,sizeof(palette));
    return 1;
}

#ifdef NATIVE_WARNING251
#include "native-warning251.inc"
#endif
