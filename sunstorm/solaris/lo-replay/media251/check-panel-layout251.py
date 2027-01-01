"""Exercise the panel's actual menu resource lists and both layout paths."""
from pathlib import Path
import tempfile
import subprocess

here = Path(__file__).resolve().parent
src = (here/'native-panel.c').read_text()
layout = src[src.index('struct toolbar_layout251 {'):src.index('extern void native_command251')]
menu = src[src.index('void native_add('):src.index('/* Synchronous context')]
code = r'''
#include <assert.h>
#include <stdlib.h>
#include <string.h>
#include "wrap251.h"
typedef unsigned Cardinal;
typedef short Position;
typedef unsigned short Dimension;
typedef void *XtPointer;
typedef unsigned long KeySym;
typedef int Boolean;
typedef char *XmString;
typedef struct {Dimension w,h;Position x,y;int managed;} *Widget, **WidgetList;
typedef struct {int name;long value;} Arg;
#define XtSetArg(a,k,v) ((a).name=(k),(a).value=(long)(v))
#define XtNumber(a) (sizeof(a)/sizeof(*(a)))
#define XtCalloc calloc
#define XtFree free
#define XtIsManaged(w) ((w)->managed)
enum {False,True,XmNwidth,XmNheight,XmNuserData,XmNx,XmNy,XmNlabelString,
      XmNsensitive,XmNmnemonic,XmNacceleratorText,XmNsubMenuId,XmNset,
      XmNindicatorType,XmONE_OF_MANY,XmN_OF_MANY,XmNunmapCallback,
      XmNdestroyCallback,XmNcascadingCallback,XmNvalueChangedCallback,
      XmNactivateCallback,xmSeparatorGadgetClass,xmCascadeButtonWidgetClass,
      xmToggleButtonGadgetClass,xmPushButtonGadgetClass,queue_closed251,
      forget_closed251,fill,run,release};
static Widget kids[96];
static Cardinal count,moves,batches;
#define XtVaGetValues(box,k,ptr,n,num,end) (*(ptr)=kids,*(num)=count)
static void XtGetValues(Widget w,Arg *a,Cardinal n) {
    while(n--) {
        switch(a->name) {
        case XmNwidth: *(Dimension*)a->value=w->w;break;
        case XmNheight: *(Dimension*)a->value=w->h;break;
        case XmNuserData: *(XtPointer*)a->value=NULL;break;
        case XmNx: *(Position*)a->value=w->x;break;
        case XmNy: *(Position*)a->value=w->y;break;
        default: abort();
        }
        ++a;
    }
}
static void XtSetValues(Widget w,Arg *a,Cardinal n) {
    assert(n==2 && a[0].name==XmNx && a[1].name==XmNy);
    w->x=a[0].value;w->y=a[1].value;++moves;
}
static void XtManageChildren(WidgetList list,Cardinal n) {
    assert(n && n==count && list==kids);
    while(n--) list[n]->managed=1;
    ++batches;
}
static long values[64];
static int klass,callbacks[64];
#define XmStringCreateLocalized strdup
#define XmStringFree free
#define XmCreatePulldownMenu(p,name,a,n) kids[1]
static Widget XtCreateWidget(char *name,int k,Widget p,Arg *a,Cardinal n) {
    klass=k;
    while(n--) {
        if(a->name==XmNlabelString) assert(!strcmp((char*)a->value,"File"));
        if(a->name==XmNacceleratorText) assert(!strcmp((char*)a->value,"Ctrl+F"));
        values[a->name]=a->value;
        ++a;
    }
    return kids[0];
}
static void XtAddCallback(Widget w,int event,int action,void *data) {
    ++callbacks[action];
}
static int menuProbe251;
enum {EnterWindowMask=16,cascade_enter251=32,XtListTail=1,XmNmapCallback=33,pane_posted251=34};
static void XtInsertEventHandler(Widget w,int mask,int nonmask,int action,void *data,int order) {
    assert(w==kids[0] && mask==EnterWindowMask && !nonmask && action==cascade_enter251);
    assert(!data && order==XtListTail);
    ++callbacks[action];
}
''' + layout + menu + r'''
int main(void) {
    struct slot251 pair[]={{26,22,2,0,0},{26,22,0,0,0},{15,22,-1,0,0}};
    assert(wrap251(pair,3,60)==46);
    assert(pair[1].x==0 && pair[2].x==28 && pair[1].y==pair[2].y);
    assert(vertical251(pair,3,50)==54);
    assert(pair[1].y==0 && pair[2].y==24 && pair[1].x==pair[2].x);
    struct toolbar_layout251 l;
    int enabled,kind,cascade,checked,axis,iteration;
    Cardinal i;
    for(i=0;i<XtNumber(kids);++i) {
        kids[i]=calloc(1,sizeof(*kids[i]));
        kids[i]->w=18+i%4;kids[i]->h=20;
    }
    native_add(NULL,NULL,0,0,0,0,0,NULL,NULL);
    assert(klass==xmSeparatorGadgetClass);
    for(enabled=0;enabled<2;++enabled)
    for(cascade=0;cascade<2;++cascade)
    for(checked=0;checked<2;++checked)
    for(kind=0;kind<=2;++kind) {
        memset(values,0,sizeof(values));memset(callbacks,0,sizeof(callbacks));
        native_add(NULL,"File",cascade,enabled,kind,checked,'F',"Ctrl+F",kids);
        assert(values[XmNlabelString] && values[XmNmnemonic]=='F');
        assert(values[XmNsensitive]==enabled && !!values[XmNacceleratorText]==!cascade);
        assert(callbacks[release]==1 && callbacks[run]==(enabled && !cascade));
        assert(callbacks[fill]==(enabled && cascade));
        assert(callbacks[cascade_enter251]==(enabled && cascade));
        assert(!!values[XmNsubMenuId]==(enabled && cascade));
        if(!cascade && kind) {
            assert(values[XmNset]==checked);
            assert(values[XmNindicatorType]==(kind==2 ? XmONE_OF_MANY : XmN_OF_MANY));
        }
    }
    for(axis=0;axis<=1;++axis)
    for(count=0;count<=96;++count) {
        for(i=0;i<count;++i) kids[i]->managed=0;
        batches=0;
        for(iteration=0;iteration<3;++iteration) {
            if(iteration==2 && count) kids[count-1]->x++;
            moves=0;
            measure_tools251(NULL,&l);
            if(axis) vertical251(l.slots,l.count,110);
            else wrap251(l.slots,l.count,125);
            position_tools251(&l);
            assert(moves==(iteration==0 ? count : (iteration==2 && count)));
            assert(batches==!!count);
        }
    }
    for(i=0;i<XtNumber(kids);++i) free(kids[i]);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    probe = Path(tmp)/'panel'
    subprocess.run(['cc','-std=gnu89','-Werror','-fsanitize=address,undefined',
                    '-I'+str(here),'-x','c','-','-o',probe],input=code,text=True,check=True)
    subprocess.run([probe],check=True)
