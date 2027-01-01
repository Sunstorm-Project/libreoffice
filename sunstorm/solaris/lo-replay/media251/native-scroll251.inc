#include <Xm/ScrollBar.h>
#include "scroll251.h"
extern int native_register(void);
struct NativeScroll {
    void *key;
    Widget shell,bar;
    struct Scroll251 state;
    void (*notify)(void*,int,int);
    int reverse;
    struct NativeScroll *next;
};
static struct NativeScroll *scrolls;
/* X starts normal key delivery at the pointer window when it is a
   descendant of the focused editor. These passive toolbar and scrollbar
   windows do not own keyboard input. Keep the editor's XIM and accelerators
   on the original event path, including the matching key release. */
static int pass_editor_keys251(Widget w) {
    XWindowAttributes current;
    XSetWindowAttributes update;
    const long keys=KeyPressMask|KeyReleaseMask;
    Window window=XtWindow(w);
    if(!XGetWindowAttributes(display,window,&current)) return 0;
    update.event_mask=current.your_event_mask & ~keys;
    update.do_not_propagate_mask=current.do_not_propagate_mask & ~keys;
    XChangeWindowAttributes(display,window,CWEventMask|CWDontPropagate,&update);
    return 1;
}
static void scroll_changed(Widget w,XtPointer arg,XtPointer data) {
    struct NativeScroll *item=(struct NativeScroll*)arg;
    XmScrollBarCallbackStruct *event=(XmScrollBarCallbackStruct*)data;
    /* Only commit the drag on release. DoScroll can synchronously dispose us. */
    item->state.value=event->value;
    if(item->notify) {
        int reason=5;
        switch(event->reason) {
        case XmCR_DECREMENT: reason=1;break;
        case XmCR_INCREMENT: reason=2;break;
        case XmCR_PAGE_DECREMENT: reason=3;break;
        case XmCR_PAGE_INCREMENT: reason=4;break;
        }
        item->notify(item->key,event->value,reason);
    } else item->state.change(item->key,event->value);
}
static void drop_scroll(struct NativeScroll **link) {
    struct NativeScroll *item=*link;
    *link=item->next;
    XtRemoveAllCallbacks(item->bar,XmNvalueChangedCallback);
    XtRemoveAllCallbacks(item->bar,XmNincrementCallback);
    XtRemoveAllCallbacks(item->bar,XmNdecrementCallback);
    XtRemoveAllCallbacks(item->bar,XmNpageIncrementCallback);
    XtRemoveAllCallbacks(item->bar,XmNpageDecrementCallback);
    if(item->notify) {
        XUnmapWindow(display,XtWindow(item->shell));
        XReparentWindow(display,XtWindow(item->shell),DefaultRootWindow(display),0,0);
        XSync(display,False);
    }
    XtDestroyWidget(item->shell);
    XtFree((char*)item);
}
int sst251_embedded_scroll_v1(void *key,const struct Scroll251 *s,int reverse,void (*notify)(void*,int,int)) {
    struct NativeScroll **link=&scrolls,*item;
    int created,resized,moved,changed;
    while(*link && (*link)->key!=key) link=&(*link)->next;
    if(*link && (!s || (*link)->state.parent!=s->parent ||
        (*link)->state.horizontal!=s->horizontal || (*link)->notify!=notify)) drop_scroll(link);
    if(!s || (!notify && !scroll_valid251(s)) || !native_register() || !display) return 0;
    item=*link;
    created=!item || item->key!=key;
    if(created) {
        item=(struct NativeScroll*)XtCalloc(1,sizeof(*item));
        item->next=*link; *link=item; item->key=key;
        item->shell=embedded_shell251("scroll",s->w,s->h,False);
        item->bar=XtVaCreateManagedWidget("scrollbar",xmScrollBarWidgetClass,item->shell,
            XmNorientation,s->horizontal?XmHORIZONTAL:XmVERTICAL,
            XmNtraversalOn,False,XmNhighlightThickness,0,NULL);
        XtAddCallback(item->bar,XmNvalueChangedCallback,scroll_changed,(XtPointer)item);
        item->notify=notify;
        if(notify) {
            XtAddCallback(item->bar,XmNincrementCallback,scroll_changed,(XtPointer)item);
            XtAddCallback(item->bar,XmNdecrementCallback,scroll_changed,(XtPointer)item);
            XtAddCallback(item->bar,XmNpageIncrementCallback,scroll_changed,(XtPointer)item);
            XtAddCallback(item->bar,XmNpageDecrementCallback,scroll_changed,(XtPointer)item);
        }
        XtRealizeWidget(item->shell);
        if(!pass_editor_keys251(item->bar) || !pass_editor_keys251(item->shell)) {
            fprintf(stderr,"Motif scrollbar keyboard routing failed\n");
            /* link can point into the middle of the list after reparenting.
               Retire only the widget whose setup failed. */
            drop_scroll(link);
            return 0;
        }
        XReparentWindow(display,XtWindow(item->shell),s->parent,s->x,s->y);
    }
    /* Reassert the requested geometry after Xt negotiates the child
       size at realization. Moving the shell needs no Xt resource update. */
    resized=created || item->state.w!=s->w || item->state.h!=s->h;
    moved=item->state.x!=s->x || item->state.y!=s->y;
    changed=created || item->reverse!=reverse || item->state.min!=s->min ||
        item->state.max!=s->max || item->state.value!=s->value ||
        item->state.visible!=s->visible || item->state.line!=s->line ||
        item->state.page!=s->page || item->state.enabled!=s->enabled;
    if(changed)
        XtVaSetValues(item->bar,XmNprocessingDirection,s->horizontal?
            (reverse?XmMAX_ON_LEFT:XmMAX_ON_RIGHT):(reverse?XmMAX_ON_TOP:XmMAX_ON_BOTTOM),
            XmNminimum,s->min,XmNmaximum,s->max,
            XmNvalue,s->value,XmNsliderSize,s->visible,XmNincrement,s->line,
            XmNpageIncrement,s->page,XmNsensitive,s->enabled,NULL);
    if(resized)
        XtVaSetValues(item->shell,XtNwidth,s->w,XtNheight,s->h,NULL);
    if(moved || resized)
        XMoveResizeWindow(display,XtWindow(item->shell),s->x,s->y,s->w,s->h);
    if(created) XtMapWidget(item->shell);
    item->reverse=reverse;
    item->state=*s;
    if(changed || moved || resized) XFlush(display);
    return 1;
}
int sst251_scroll(void *key,const struct Scroll251 *s) {
    return sst251_embedded_scroll_v1(key,s,0,NULL);
}
#include "native-strip251.inc"
