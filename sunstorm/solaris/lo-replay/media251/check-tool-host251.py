# SPDX-License-Identifier: MPL-2.0
"""Exercise the native toolbar command loop with instrumented Xt resources."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
root=Path(__file__).resolve().parent
src=(root/'native-command251.inc').read_text()
body=src[src.index('static Widget build_commands251'):src.index('int sst251_popup_v6')]
test=r'''
#include "form251.h"
#include <assert.h>
#include <stdarg.h>
#include <stdlib.h>
typedef struct widget *Widget,**WidgetList;
typedef unsigned Cardinal;
typedef void *XtPointer,*XtCallbackProc;
typedef char *XmString;
struct widget {int type,id,sensitive,managed,callback; Widget submenu; const char *accel,*caption;};
enum {xmSeparatorGadgetClass=1,xmRowColumnWidgetClass,xmToggleButtonWidgetClass,
 xmPushButtonWidgetClass,xmCascadeButtonWidgetClass,XmNsubMenuId,XmNaccelerator,XmNacceleratorText,XmNuserData,XmNchildren,XmNnumChildren,XmNmarginWidth,
 XmNmarginHeight,XmNspacing,XmNset,XmNindicatorType,XmONE_OF_MANY,XmN_OF_MANY};
struct icon_batch251 {int paint;};
static struct widget nodes[8],bar;
static Widget children[8];
static struct widget mockPane,leaf;
static Widget subchildren[]={&leaf};
static Cardinal subcount;
#define XmIsCascadeButton(w) ((w)->type==xmCascadeButtonWidgetClass)
#define XmCreatePulldownMenu(parent,name,args,n) (&mockPane)
#define XmStringCreateLocalized(x) (x)
#define XmStringFree(x) ((void)0)
static Cardinal count;
#define False 0
#define init_icons251(x) ((void)0)
#define end_paint251(x) ((void)0)
#define batch_icon251(w,r,b) (abort(),0)
#define XmIsRowColumn(w) ((w)->type==xmRowColumnWidgetClass)
#define XtManageChild(w) ((w)->managed=1)
#define XtUnmanageChild(w) ((w)->managed=0)
#define XtSetSensitive(w,x) ((w)->sensitive=(x))
#define XtAddCallback(w,a,b,c) ((w)->callback++)
static void XtVaSetValues(Widget w,int key,...) {
    va_list args;va_start(args,key);
    if(key==XmNuserData) w->id=va_arg(args,int);
    else {
        assert(key==XmNaccelerator);
        w->accel=va_arg(args,const char*);
        assert(va_arg(args,int)==XmNacceleratorText);
        w->caption=va_arg(args,XmString);
    }
    va_end(args);
}
#define label251(w,t) assert(!XmIsRowColumn(w))
#define XmToggleButtonSetState(w,v,f) assert((w)->type==xmToggleButtonWidgetClass)
static Widget XtVaCreateWidget(char *name,int type,Widget pane,...) {
    Widget w;
    if(pane==&bar) {assert(count<8);w=&nodes[count];children[count++]=w;}
    else {assert(pane==&mockPane && !subcount);subcount++;w=&leaf;}
    w->type=type;
    va_list args;va_start(args,pane);
    if(type==xmCascadeButtonWidgetClass) {
        assert(va_arg(args,int)==XmNsubMenuId);
        w->submenu=va_arg(args,Widget);
    } else if(type!=xmPushButtonWidgetClass && va_arg(args,int)==XmNuserData) w->id=va_arg(args,int);
    va_end(args);
    return w;
}
static void XtVaGetValues(Widget w,int key,...) {
    va_list args;va_start(args,key);
    if(key==XmNuserData) *va_arg(args,int*)=w->id;
    else {
        if(key==XmNsubMenuId) {
            *va_arg(args,Widget*)=w->submenu;
            va_end(args);return;
        }
        assert((w==&bar || w==&mockPane) && key==XmNchildren);
        *va_arg(args,WidgetList*)=w==&bar?children:subchildren;
        assert(va_arg(args,int)==XmNnumChildren);
        *va_arg(args,Cardinal*)=w==&bar?count:subcount;
    }
    va_end(args);
}
''' +body+r'''
int main(void) {
    struct command251 rows[]={{"",4,0,1},{"",1,1,0},{"Toggle",2,1,1},{"",4,1,0}};
    assert(build_commands251(&bar,rows,4,NULL,NULL)==&bar);
    assert(count==4 && nodes[2].callback==1 && nodes[2].id==3);
    assert(!nodes[0].managed && nodes[3].managed && !nodes[3].sensitive);
    assert(!nodes[0].callback && !nodes[3].callback);
    assert(tool_host251(&bar,1)==nodes && tool_host251(&bar,2)==nodes+3);
    assert(!tool_host251(&bar,0) && !tool_host251(&bar,3));
    rows[0].visible=1;rows[3].enabled=1;
    assert(refresh_commands251(&bar,rows,4));
    assert(nodes[0].managed && nodes[3].sensitive);
    assert(!refresh_commands251(&bar,rows,3));
    rows[0].kind=2;assert(!refresh_commands251(&bar,rows,4));
    count=0;
    struct command251 action={.text="Copy",.visible=1,.enabled=1,.base=1,
        .accelerator="Ctrl<Key>c",.shortcut="Ctrl+C"};
    struct command251 cascade={.text="Edit",.visible=1,.enabled=1,.children=&action,.child_count=1};
    assert(build_commands251(&bar,&cascade,1,NULL,NULL)==&bar);
    assert(nodes[0].submenu==&mockPane && !nodes[0].callback && nodes[0].id==1);
    assert(leaf.id==2 && leaf.callback==1 && leaf.managed && leaf.sensitive);
    assert(leaf.accel==action.accelerator && leaf.caption==action.shortcut);
    action.visible=action.enabled=0;
    assert(refresh_commands251(&bar,&cascade,1) && !leaf.managed && !leaf.sensitive);
    cascade.child_count=0;
    assert(!refresh_commands251(&bar,&cascade,1));
}
'''
with TemporaryDirectory() as temp:
    exe=Path(temp)/'hosts'
    run(['cc','-std=c99','-I',root,'-fsanitize=address,undefined','-x','c','-','-o',exe],
        input=test,text=True,check=True)
    run([exe],check=True)
