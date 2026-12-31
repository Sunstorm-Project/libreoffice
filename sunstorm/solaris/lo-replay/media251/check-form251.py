"""Compile the actual Motif change handler with a fake widget surface on the host."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
root=Path(__file__).resolve().parent
src=(root/'native-form251.inc').read_text()
selection=(root/'native-tree251.inc').read_text()
selection=selection[selection.index('static void sync_selection251'):]
def section(a,b):
    return src[src.index(a):src.index(b)]
test=r'''
#include "form251.h"
#include <assert.h>
#include <stdlib.h>
#include <string.h>
typedef struct widget { int enabled,checked,pos; } *Widget;
typedef void *XtPointer;
#define False 0
typedef int Boolean;
typedef unsigned long KeySym;
typedef struct {int type; struct {unsigned state; KeySym sym;} xkey;} XEvent;
enum {KeyPress=2, ShiftMask=1, ControlMask=4, Mod1Mask=8, XK_Return=13, XK_KP_Enter=14};
#define XLookupKeysym(key,index) ((key)->sym)
typedef struct { int item_position,reason,selected_item_count; int *selected_item_positions; } XmListCallbackStruct;
typedef struct { int reason; } XmScrollBarCallbackStruct;
typedef struct { int click_count; } XmPushButtonCallbackStruct;
typedef void *XmString;
struct widget_binding251 {int watchingRows;};
enum {XmBROWSE_SELECT,XmMULTIPLE_SELECT,XmEXTENDED_SELECT,
      XmCR_DECREMENT,XmCR_INCREMENT,XmCR_PAGE_DECREMENT,XmCR_PAGE_INCREMENT,
      XmCR_DRAG,XmCR_VALUE_CHANGED,XmCR_DEFAULT_ACTION,XmCR_EXTENDED_SELECT,XmARROW_UP};
#define XmNvalue 1
#define XmNselectionPolicy 2
#define XmNuserData 3
#define XmNarrowDirection 4
#define XmNsubMenuId 5
#define XtVaGetValues(w,k,v,end) do {if((k)==XmNselectionPolicy) *(unsigned char*)(v)=XmBROWSE_SELECT; else if((k)==XmNvalue || (k)==XmNuserData) *(int*)(v)=(w)->pos; else abort();}while(0)
#define XtVaSetValues(...) abort()
#define XmListDeselectPos(...) abort()
#define XtParent(w) (w)
#define XtNameToWidget(...) (abort(),NULL)
#define XtManageChild(...) abort()
#define XtUnmanageChild(...) abort()
#define XmTextFieldSetString(...) abort()
#define XmTextFieldSetInsertionPosition(...) abort()
#define XmTextGetString(...) (abort(),NULL)
#define XmIsTextField(...) (abort(),0)
#define XmScaleSetValue(...) abort()
#define XmListDeleteAllItems(...) abort()
#define XmListAddItemUnselected(...) abort()
#define XmStringFree(...) abort()
#define fill_rows251(...) (abort(),0)
#define column_row251(...) (abort(),NULL)
#define watch_rows251(...) abort()
#define queue_rows251(...) abort()
#define busy_state251(...) abort()
#define show_page251(...) abort()
#define refresh_commands251(...) (abort(),0)
#define combo_rows251(...) abort()
#define update_calendar251(...) abort()
#define wrap_label251(...) abort()
#define button_icon251(...) (abort(),0)
static int ranges;
#define range_resources251(w,a) (++ranges)
#define XmListPosSelected(w,i) ((w)->pos==(i))
#define XmListDeselectAllItems(w) ((w)->pos=0)
#define XmListSelectPos(w,i,notify) do {assert(!(notify)); (w)->pos=(i);}while(0)
#define XmListSetPos(w,i) assert((w)->pos==(i))
#define XmTextFieldGetString(w) NULL
#define XtFree(s) free(s)
#define XmToggleButtonGetState(w) ((w)->checked)
#define XmToggleButtonSetState(w,v,notify) do { assert(!(notify)); (w)->checked=(v); } while(0)
#define XtSetSensitive(w,v) ((w)->enabled=(v))
#define label251(w,s) 0
#define form_caption251(f,i) 1
''' + section('struct form251 {','static int label251') + selection + section('static struct form251 *live_form251;', 'void sst251_indicator_v1') + section('static void sync_change251(struct form251 *,int,int);', 'static void spin_commit251') + r'''
static int clicks,activation;
static int activate(void *data,int i,const char *value,int state) {
    assert(i==35 && !value && state==ENTRY_ACTIVATE251);
    ++clicks;
    return activation;
}
static int change(void *data,int i,const char *value,int state) {
    struct item251 *a=data;
    assert(!value && i==35);
    ++clicks;
    a[0].checked=0;
    a[35].checked=1;
    a[36].enabled=0;
    return 1;
}
static int row;
static int browse(void *data,int i,const char *value,int state) {
    struct item251 *a=data;
    assert(i==35 && !value && state==row);
    a[i].checked=row;
    a[36].checked=-1;
    return 1;
}
static int toggle_column(void *data,int i,const char *value,int state) {
    assert(i==35 && state==4 && value && *value=='T');
    assert(((const struct celltoggle251 *)value)->column==32766);
    return 1;
}
static int scroll(void *data,int i,const char *value,int state) {
    assert(i==35 && state==17 && value && !strcmp(value,"4"));
    return 1;
}
static int remount(void *data,int i,const char *value,int state) {
    assert(i==35 && !value && state==2);
    return REMOUNT251;
}
static int dispose(void *data,int i,const char *value,int state) {
    free(live_form251);
    live_form251=NULL;
    return -1;
}
int main(void) {
    struct item251 items[37]={0};
    struct widget widgets[37]={0};
    Widget ptrs[37];
    for(int i=0;i<37;i++) {
        ptrs[i]=widgets+i;
        items[i].enabled=1;
        items[i].kind=RADIO251;
    }
    items[1].checked=1; /* separate group */
    widgets[0].checked=widgets[35].checked=1;
    struct form251 *f=calloc(1,sizeof(*f));
    *f=(struct form251){.items=items,.count=37,.result=-2,.widgets=ptrs,.change=change,.model=items};
    struct binding251 b={f,35};
    for(int async=0;async<2;async++) {
        live_form251=async?f:NULL;
        for(int again=0;again<2;again++) {
            widgets[35].checked=!again;
            form_change251(ptrs[35],&b,NULL);
            assert(!widgets[0].checked && widgets[1].checked && widgets[35].checked);
            assert(widgets[35].enabled && !widgets[36].enabled && f->result==-2);
        }
    }
    assert(clicks==4);
    f->change=activate;
    for(int async=0;async<2;async++) {
        live_form251=async?f:NULL;
        for(int pass=0;pass<2;pass++) {
            Boolean dispatch=1;
            XEvent e={KeyPress,{ControlMask,pass?XK_KP_Enter:XK_Return}};
            int before=clicks;
            entry_key251(ptrs[35],&b,&e,&dispatch);
            assert(dispatch && clicks==before);
            e.xkey.state=0;
            activation=pass?ENTRY_DEFAULT251:1;
            entry_key251(ptrs[35],&b,&e,&dispatch);
            assert(dispatch==pass && clicks==before+1 && f->result==-2);
        }
    }
    items[35].kind=items[36].kind=LIST251;
    items[35].length=items[36].length=12;
    f->change=browse;
    for(row=0;row<12;row++) {
        XmListCallbackStruct e={row+1};
        widgets[36].pos=2;
        form_change251(ptrs[35],&b,&e);
        assert(widgets[35].pos==row+1 && !widgets[36].pos && f->result==-2);
    }
    f->change=toggle_column;
    XmListCallbackStruct lastColumn={5,-32772};
    form_change251(ptrs[35],&b,&lastColumn);
    f->change=browse;
    for(int bad=0;bad<=13;bad+=13) {
        XmListCallbackStruct e={bad};
        form_change251(ptrs[35],&b,&e);
        assert(f->result==-1);
        f->result=-2;
    }
    items[35].kind=RADIO251;
    f->change=scroll;
    items[35].kind=SCROLL251;
    widgets[35].pos=17;
    XmScrollBarCallbackStruct ev={XmCR_PAGE_INCREMENT};
    f->updating=1;
    form_change251(ptrs[35],&b,&ev);
    assert(!ranges);
    f->updating=0;
    form_change251(ptrs[35],&b,&ev);
    assert(ranges==1 && f->result==-2);
    items[35].kind=BOOK251;
    widgets[35].pos=3;
    f->change=remount;
    for(int async=0;async<2;async++) {
        live_form251=async?f:NULL;
        form_change251(ptrs[35],&b,NULL);
        assert(f->result==REMOUNT251);
        f->result=-2;
    }
    items[35].kind=RADIO251;
    f->change=dispose;
    form_change251(ptrs[35],&b,NULL);
    assert(!live_form251);
    live_form251=b.form=calloc(1,sizeof(*f));
    b.form->change=dispose;
    b.form->result=-2;
    Boolean dispatch=1;
    XEvent enter={KeyPress,{0,XK_Return}};
    entry_key251(ptrs[35],&b,&enter,&dispatch);
    assert(!dispatch && !live_form251);
}
'''
with TemporaryDirectory() as tmp:
    exe=Path(tmp)/'check'
    run(['cc','-std=c99','-fsanitize=address,undefined','-I',str(root),'-x','c','-','-o',str(exe)],input=test,text=True,check=True)
    run([exe],check=True)
