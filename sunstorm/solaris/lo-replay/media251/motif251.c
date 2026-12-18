/* Private Xt backend experiment. The caller owns the model and Xt loop.
   Keep X11 headers out of the VCL translation unit. */
#include <Xm/Xm.h>
#include <Xm/RowColumn.h>
#include <Xm/CascadeB.h>
#include <Xm/PushBG.h>
#include <Xm/SeparatoG.h>
#include <stdio.h>
#include "motif251.h"

static void activate(Widget w, XtPointer data, XtPointer event)
{
    struct Menu251Item *item = (struct Menu251Item *)data;
    (void)w; (void)event;
    if (item->enabled && item->dispatch)
        item->dispatch(item->owner, item->id);
}

static void cascade(Widget w, XtPointer data, XtPointer event)
{
    struct Menu251Group *group = (struct Menu251Group *)data;
    unsigned i;
    Widget pane;
    (void)event;
    XtVaGetValues(w, XmNsubMenuId, &pane, NULL);
    if (group->refresh) group->refresh(group);
    for (i=0; i<group->count; ++i) {
        struct Menu251Item *item = group->items+i;
        if (!item->widget) {
            if (!item->label)
                item->widget = XmCreateSeparatorGadget(pane,"line",NULL,0);
            else {
                XmString s = XmStringCreateLocalized((char *)item->label);
                item->widget = XtVaCreateWidget("command",xmPushButtonGadgetClass,
                    pane,XmNlabelString,s,NULL);
                XmStringFree(s);
                XtAddCallback(item->widget,XmNactivateCallback,activate,(XtPointer)item);
            }
            XtManageChild(item->widget);
        }
        if (item->label) XtSetSensitive(item->widget,item->enabled);
    }
}

void *menu251_attach(void *parent, struct Menu251Group *groups, unsigned count)
{
    unsigned i;
    Widget bar = XmCreateMenuBar(parent,"officeMenu",NULL,0);
    for (i=0; i<count; ++i) {
        Widget pane = XmCreatePulldownMenu(bar,"popup",NULL,0);
        XmString label = XmStringCreateLocalized((char *)groups[i].label);
        Widget button = XtVaCreateManagedWidget("group",xmCascadeButtonWidgetClass,
            bar,XmNlabelString,label,XmNsubMenuId,pane,NULL);
        XmStringFree(label);
        XtAddCallback(button,XmNcascadingCallback,cascade,(XtPointer)&groups[i]);
    }
    XtManageChild(bar);
    return bar;
}

#ifdef MENU251_TEST
#include <stdlib.h>
static unsigned last, calls;
static void record(void *owner, unsigned short id)
{
    (void)owner;
    last=id; ++calls;
    printf("selected %u\n",last); fflush(stdout);
}
int main(int argc, char **argv)
{
    XtAppContext ctx;
    Widget shell,bar,file,first;
    struct Menu251Item items[]={
        {"Open",1,1,record,NULL,NULL},{"Save",2,0,record,NULL,NULL},
        {NULL,0,0,NULL,NULL,NULL},{"Close",3,1,record,NULL,NULL}};
    struct Menu251Group groups[]={{"File",items,4,NULL}};
    shell=XtVaAppInitialize(&ctx,"Menu251",NULL,0,&argc,argv,NULL,NULL);
    bar=menu251_attach(shell,groups,1);
    XtRealizeWidget(shell);
    file=XtNameToWidget(bar,"group");
    if (!file || items[0].widget) return 2;
    XtCallCallbacks(file,XmNcascadingCallback,NULL);
    first=items[0].widget;
    if (!first || XtIsSensitive(items[1].widget)) return 3;
    XtCallCallbacks(first,XmNactivateCallback,NULL);
    if (last!=1 || calls!=1) return 4;
    items[1].enabled=1;
    XtCallCallbacks(file,XmNcascadingCallback,NULL);
    if (first!=items[0].widget || !XtIsSensitive(items[1].widget)) return 5;
    XtCallCallbacks(items[1].widget,XmNactivateCallback,NULL);
    if (last!=2 || calls!=2) return 6;
    printf("menu ok depth=%d\n",DefaultDepthOfScreen(XtScreen(shell)));
    fflush(stdout);
    if (getenv("MENU251_INTERACTIVE")) XtAppMainLoop(ctx);
    XtDestroyWidget(shell);
    return 0;
}
#endif
