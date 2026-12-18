"""Compile the actual Motif change handler with a fake widget surface on the host."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
root=Path(__file__).resolve().parent
src=(root/'native-form251.inc').read_text()
def section(a,b):
    return src[src.index(a):src.index(b)]
test=r'''
#include "form251.h"
#include <assert.h>
#include <stdlib.h>
typedef struct widget { int enabled,checked,pos; } *Widget;
typedef void *XtPointer;
#define False 0
typedef struct { int item_position; } XmListCallbackStruct;
#define XmListPosSelected(w,i) ((w)->pos==(i))
#define XmListDeselectAllItems(w) ((w)->pos=0)
#define XmListSelectPos(w,i,notify) do {assert(!(notify)); (w)->pos=(i);}while(0)
#define XmListSetPos(w,i) assert((w)->pos==(i))
#define XmTextFieldGetString(w) NULL
#define XtFree(s) free(s)
#define XmToggleButtonGetState(w) ((w)->checked)
#define XmToggleButtonSetState(w,v,notify) do { assert(!(notify)); (w)->checked=(v); } while(0)
#define XtSetSensitive(w,v) ((w)->enabled=(v))
#define label251(w,s) ((void)0)
''' + section('struct form251 {','static void label251') + section('static struct form251 *live_form251;', 'struct form_session251 {') + r'''
static int clicks;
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
    *f=(struct form251){items,37,-2,ptrs,change,items};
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
    items[35].kind=items[36].kind=LIST251;
    items[35].length=items[36].length=12;
    f->change=browse;
    for(row=0;row<12;row++) {
        XmListCallbackStruct e={row+1};
        widgets[36].pos=2;
        form_change251(ptrs[35],&b,&e);
        assert(widgets[35].pos==row+1 && !widgets[36].pos && f->result==-2);
    }
    for(int bad=0;bad<=13;bad+=13) {
        XmListCallbackStruct e={bad};
        form_change251(ptrs[35],&b,&e);
        assert(f->result==-1);
        f->result=-2;
    }
    items[35].kind=RADIO251;
    f->change=dispose;
    form_change251(ptrs[35],&b,NULL);
    assert(!live_form251);
}
'''
with TemporaryDirectory() as tmp:
    exe=Path(tmp)/'check'
    run(['cc','-std=c99','-fsanitize=address,undefined','-I',str(root),'-x','c','-','-o',str(exe)],input=test,text=True,check=True)
    run([exe],check=True)
