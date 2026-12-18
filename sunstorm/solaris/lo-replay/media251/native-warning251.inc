#include <Xm/MessageB.h>
#include <Xm/Protocols.h>

static void warning_done251(Widget widget, XtPointer done, XtPointer call) {
    *(int *)done = 1;
}

/* ShowNativeErrorBox is synchronous, with one OK button and no response value. */
static int message251(char *title, char *message, unsigned char kind, Window parent) {
    Widget shell, box;
    XmString body;
    Atom close;
    int done = 0;
    if (!display || !ctx) return 0;
    body = XmStringCreateLtoR(message, XmFONTLIST_DEFAULT_TAG);
    if (!body) return 0;
    shell = XtVaAppCreateShell("warning", "Office", topLevelShellWidgetClass,
        display, XtNtitle, title, XmNdeleteResponse, XmDO_NOTHING,
        XtNmappedWhenManaged, False, NULL);
    box = XtVaCreateWidget("warningBox", xmMessageBoxWidgetClass, shell,
        XmNdialogType, kind, XmNmessageString, body,
        XmNautoUnmanage, False, NULL);
    XmStringFree(body);
    XtUnmanageChild(XmMessageBoxGetChild(box, XmDIALOG_HELP_BUTTON));
    XtUnmanageChild(XmMessageBoxGetChild(box, XmDIALOG_CANCEL_BUTTON));
    XtAddCallback(box, XmNokCallback, warning_done251, (XtPointer)&done);
    XtAddCallback(box, XmNcancelCallback, warning_done251, (XtPointer)&done);
    close = XInternAtom(display, "WM_DELETE_WINDOW", False);
    XmAddWMProtocolCallback(shell, close, warning_done251, (XtPointer)&done);
    XtManageChild(box);
    XtRealizeWidget(shell);
    if (parent) {
        XWindowAttributes a;
        Window child;
        Dimension w,h;
        int sw=WidthOfScreen(XtScreen(shell)),sh=HeightOfScreen(XtScreen(shell));
        int cx=sw/2,cy=sh/2,x,y;
        /* Writer can issue the message before its modeless parent is mapped. */
        if (XGetWindowAttributes(display,parent,&a) && a.map_state==IsViewable &&
            XTranslateCoordinates(display,parent,a.root,a.width/2,a.height/2,&x,&y,&child)) {
            cx=x;
            cy=y;
        }
        XtVaGetValues(shell,XmNwidth,&w,XmNheight,&h,NULL);
        x=cx-w/2;
        y=cy-h/2;
        if (x+w>sw-8) x=sw-w-8;
        if (y+h>sh-8) y=sh-h-8;
        XtVaSetValues(shell,XtNx,x<8?8:x,XtNy,y<32?32:y,NULL);
    }
    if (parent) XSetTransientForHint(display, XtWindow(shell), parent);
    XtAddGrab(shell, True, False);
    XtMapWidget(shell);
    while (!done) XtAppProcessEvent(ctx, XtIMAll);
    XtRemoveGrab(shell);
    XtDestroyWidget(shell);
    XFlush(display);
    return 1;
}

__attribute__((visibility("hidden"))) int native_warning251(char *title, char *message) {
    return message251(title, message, XmDIALOG_WARNING, None);
}
#ifdef INFO_PLUGIN251
int sst251_information(unsigned long parent, const char *message) {
    if (!display || !ctx) return 0;
    if (getenv("SST251_LINGU_TRACE")) fprintf(stderr,"lingu251 Motif information\n");
    return message251("Information", (char *)message, XmDIALOG_INFORMATION, parent);
}
#endif

#ifdef DIALOG_PLUGIN251
#include <Xm/PushB.h>
struct choice251 { int *result; int value; };
static void choose251(Widget w, XtPointer data, XtPointer event) {
    struct choice251 *choice = (struct choice251 *)data;
    *choice->result = choice->value;
}

/* Return an index, never an office response ID. Close and Escape share the
   cancel action even when the middle button means Discard. */
#include "form251.h"
struct prompt_session251 {
    struct choice251 choices[3];
    Widget shell;
    int result;
    void *model;
    finish251 finish;
};
static struct prompt_session251 *pending_prompt251;
static void drain_prompt251(void) {
    struct prompt_session251 *s=pending_prompt251;
    if (s && s->result>=0) {
        int result=s->result;
        s->result=-1;
        s->finish(s->model,result);
    }
}
static void close_prompt251(struct prompt_session251 *s) {
    XtRemoveGrab(s->shell);
    XtDestroyWidget(s->shell);
    XFlush(display);
}
static void drop_prompt251(void *model) {
    struct prompt_session251 *s=pending_prompt251;
    if (!s || s->model!=model) return;
    pending_prompt251=NULL;
    close_prompt251(s);
    free(s);
}
static int make_prompt251(struct prompt_session251 *s,unsigned long parent, const char *title, const char *text,
                  int kind, int count, const char **names, int def, int cancel) {
    struct choice251 *choices=s->choices;
    static const unsigned char slots[]={XmDIALOG_OK_BUTTON,XmDIALOG_CANCEL_BUTTON,XmDIALOG_HELP_BUTTON};
    s->result=-1;
    Widget shell, box, buttons[3];
    XmString body;
    Dimension width,height;
    int i,x,y,sw,sh,order[3],n=0;
    XWindowAttributes attr;
    Window child;
    char label[160];
    if (!ctx || !display || count<1 || count>3 || cancel<0 || cancel>=count) return -1;
    /* Solaris Motif reserves slot 1 for Escape. Default can be No.
       Never place a destructive action in the Cancel slot. */
    if (def<0) def=cancel;
    if (def>=count) return -1;
    order[0]=order[1]=order[2]=-1;
    order[count==1?0:1]=cancel;
    if (def!=cancel) order[0]=def;
    for (i=0;i<count;i++) {
        if (strlen(names[i])>=sizeof label) return -1;
        if (i!=cancel && i!=order[0]) {
            if (order[0]<0) order[0]=i;
            else order[2]=i;
        }
    }
    for (i=0;i<count;i++) if (order[i]==def) n=i;
    body=XmStringCreateLtoR((char *)text,XmFONTLIST_DEFAULT_TAG);
    if (!body) return -1;
    shell=XtVaAppCreateShell("prompt","Office",topLevelShellWidgetClass,display,
        XtNtitle,*title?title:"LibreOffice",XmNdeleteResponse,XmDO_NOTHING,
        XtNmappedWhenManaged,False,NULL);
    box=XtVaCreateWidget("promptBox",xmMessageBoxWidgetClass,shell,
        XmNdialogType,kind==1?XmDIALOG_WARNING:kind==2?XmDIALOG_QUESTION:
            kind==3?XmDIALOG_ERROR:kind==4?XmDIALOG_INFORMATION:XmDIALOG_MESSAGE,
        XmNdefaultButtonType,slots[n],
        XmNmessageString,body,XmNautoUnmanage,False,NULL);
    XmStringFree(body);
    for (i=0;i<3;i++) {
        int j,k=0,index;
        KeySym mnemonic=NoSymbol;
        XmString caption;
        Widget b=XmMessageBoxGetChild(box,slots[i]);
        if (i>=count) { XtUnmanageChild(b); continue; }
        index=order[i];
        buttons[index]=b;
        for (j=0;names[index][j];j++) {
            if (names[index][j]=='~' && names[index][j+1]) {
                ++j;
                if (names[index][j]!='~') mnemonic=(unsigned char)names[index][j];
            }
            label[k++]=names[index][j];
        }
        label[k]=0;
        caption=XmStringCreateLocalized(label);
        XtVaSetValues(b,XmNlabelString,caption,XmNmnemonic,mnemonic,NULL);
        XmStringFree(caption);
        choices[index].result=&s->result;
        choices[index].value=index;
        XtAddCallback(b,XmNactivateCallback,choose251,(XtPointer)&choices[index]);
    }
    XtVaSetValues(box,XmNinitialFocus,buttons[def],NULL);
    XtAddCallback(box,XmNcancelCallback,choose251,(XtPointer)&choices[cancel]);
    XmAddWMProtocolCallback(shell,XInternAtom(display,"WM_DELETE_WINDOW",False),
        choose251,(XtPointer)&choices[cancel]);
    XtManageChild(box);
    XtRealizeWidget(shell);
    XtVaGetValues(shell,XmNwidth,&width,XmNheight,&height,NULL);
    sw=WidthOfScreen(XtScreen(shell)); sh=HeightOfScreen(XtScreen(shell));
    if (width+16>sw || height+48>sh) { XtDestroyWidget(shell); return -1; }
    x=sw/2; y=sh/2;
    if (parent && XGetWindowAttributes(display,parent,&attr) && attr.map_state==IsViewable) {
        XTranslateCoordinates(display,parent,attr.root,attr.width/2,attr.height/2,&x,&y,&child);
        XSetTransientForHint(display,XtWindow(shell),parent);
    }
    x-=width/2; y-=height/2;
    if (x+width>sw-8) x=sw-width-8;
    if (y+height>sh-8) y=sh-height-8;
    XtVaSetValues(shell,XtNx,x<8?8:x,XtNy,y<32?32:y,NULL);
    XtAddGrab(shell,True,False);
    XtMapWidget(shell);
    s->shell=shell;
    XFlush(display);
    return 0;
}
int sst251_prompt(unsigned long parent, const char *title, const char *text,
                  int kind, int count, const char **names, int def, int cancel) {
    struct prompt_session251 s;
    if (make_prompt251(&s,parent,title,text,kind,count,names,def,cancel)<0) return -1;
    while (s.result<0) XtAppProcessEvent(ctx,XtIMAll);
    close_prompt251(&s);
    return s.result;
}
drop251 sst251_begin_prompt(unsigned long parent, const char *title, const char *text,
                  int kind, int count, const char **names, int def, int cancel,void *model,finish251 finish) {
    struct prompt_session251 *s;
    if (pending_prompt251 || !model || !finish) return NULL;
    s=calloc(1,sizeof(*s));
    if (!s) return NULL;
    if (make_prompt251(s,parent,title,text,kind,count,names,def,cancel)<0) {
        free(s);
        return NULL;
    }
    s->model=model;
    s->finish=finish;
    pending_prompt251=s;
    return drop_prompt251;
}
#endif

#ifdef DIALOG_PLUGIN251
#include "native-form251.inc"
#endif
