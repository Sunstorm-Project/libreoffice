#include <Xm/Xm.h>
#include <Xm/Protocols.h>
#include <X11/Shell.h>
#include <stdio.h>
extern void *menu251_current(void *);
extern void menu251_release(void *);
static XtAppContext context;
static Display *display;
static Widget shell;
static void *group;
static int in_dispatch;

int menu251_pending(int fd, void *state)
{
    (void)fd; (void)state;
    return display && !in_dispatch && (XtAppPending(context) & XtIMXEvent);
}
int menu251_dispatch(int fd, void *state)
{
    if (!menu251_pending(fd,state)) return 0;
    in_dispatch=1;
    XtAppProcessEvent(context, XtIMXEvent);
    in_dispatch=0;
    return 1;
}
void menu251_end(void)
{
    if (shell) XtDestroyWidget(shell);
    shell=NULL;
    if (group) menu251_release(group);
    group=NULL;
    if (display) XtCloseDisplay(display);
    display=NULL;
    if (context) XtDestroyApplicationContext(context);
    context=NULL;
}
int menu251_open(void)
{
    static char name[]="officeMenu";
    char *argv[]={name,NULL};
    int argc=1;
    if(in_dispatch || display) return -1;
    XtToolkitInitialize();
    context=XtCreateApplicationContext();
    display=XtOpenDisplay(context,NULL,name,"OfficeMenu",NULL,0,&argc,argv);
    if(!display || ConnectionNumber(display)<=0 || ConnectionNumber(display)>=128)
        goto failed;
    shell=XtVaAppCreateShell(name,"OfficeMenu",applicationShellWidgetClass,
         display,XmNdeleteResponse,XmUNMAP,XtNtitle,"Sunstorm File",NULL);
    group=menu251_current(shell);
    if(!group) goto failed;
    XtRealizeWidget(shell);
    XFlush(display);
    fprintf(stderr,"Motif menu attached fd=%d\n",ConnectionNumber(display));
    return ConnectionNumber(display);
failed:
    menu251_end();
    fprintf(stderr,"Motif menu unavailable\n");
    return -1;
}
