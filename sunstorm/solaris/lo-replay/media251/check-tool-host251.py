# SPDX-License-Identifier: MPL-2.0
"""Exercise the native toolbar command loop with instrumented Xt resources."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
root=Path(__file__).resolve().parent
src=(root/'native-command251.inc').read_text()
body=src[src.index('static Widget build_commands251'):src.index('int sst251_popup_v5')]
test=r'''
#include "form251.h"
#include <assert.h>
#include <stdarg.h>
#include <stdlib.h>
typedef struct widget *Widget,**WidgetList;
typedef unsigned Cardinal;
typedef void *XtPointer,*XtCallbackProc;
struct widget {int type,id,sensitive,managed,callback;};
enum {xmSeparatorGadgetClass=1,xmRowColumnWidgetClass,xmToggleButtonWidgetClass,
 xmPushButtonWidgetClass,XmNuserData,XmNchildren,XmNnumChildren,XmNmarginWidth,
 XmNmarginHeight,XmNspacing,XmNset,XmNindicatorType,XmONE_OF_MANY,XmN_OF_MANY};
struct icon_batch251 {int paint;};
static struct widget nodes[8],bar;
static Widget children[8];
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
#define XtVaSetValues(w,key,x,...) ((w)->id=(x))
#define label251(w,t) assert(!XmIsRowColumn(w))
#define XmToggleButtonSetState(w,v,f) assert((w)->type==xmToggleButtonWidgetClass)
static Widget XtVaCreateWidget(char *name,int type,Widget pane,...) {
    assert(pane==&bar && count<8);
    Widget w=&nodes[count];children[count++]=w;w->type=type;
    va_list args;va_start(args,pane);
    if(type!=xmPushButtonWidgetClass && va_arg(args,int)==XmNuserData) w->id=va_arg(args,int);
    va_end(args);
    return w;
}
static void XtVaGetValues(Widget w,int key,...) {
    va_list args;va_start(args,key);
    if(key==XmNuserData) *va_arg(args,int*)=w->id;
    else {
        assert(w==&bar && key==XmNchildren);
        *va_arg(args,WidgetList*)=children;
        assert(va_arg(args,int)==XmNnumChildren);
        *va_arg(args,Cardinal*)=count;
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
}
'''
with TemporaryDirectory() as temp:
    exe=Path(temp)/'hosts'
    run(['cc','-std=c99','-I',root,'-fsanitize=address,undefined','-x','c','-','-o',exe],
        input=test,text=True,check=True)
    run([exe],check=True)
