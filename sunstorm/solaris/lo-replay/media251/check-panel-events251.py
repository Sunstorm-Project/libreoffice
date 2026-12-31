# SPDX-License-Identifier: MPL-2.0
"""Exercise the actual nonmodal Xt dispatch and cascade wake with a fake clock."""
from pathlib import Path
import subprocess
import tempfile

here=Path(__file__).resolve().parent
c=(here/'native-panel.c').read_text()
cpp=(here/'native-panel.cxx').read_text()
wake=cpp[cpp.index('static Timer *helpWake251;'):cpp.index('namespace {')]
events=c[c.index('static void cascade_enter251('):c.index('int native_start(')]
assert 'native_cascade_wake251(0);' in c[c.index('void native_stop('):]
code=r'''
#include <cassert>
#include <cstddef>
using Widget=int;
using XtPointer=void*;
using Boolean=int;
struct XEvent { int type; };
enum { EnterNotify=7, XmMENU_BAR=1, XmMENU_PULLDOWN=2, XmNrowColumnType=3,
       XmNmappingDelay=4, XtIMXEvent=1, XtIMTimer=2, XtIMAlternateInput=4 };
static int type,delay,display,ctx,busy,sensitive,pending,drains,processed,live,starts;
static unsigned deadline;
static bool XtIsSensitive(int) {return sensitive;}
static int XtParent(int w) {return w+1;}
static void XtVaGetValues(int w,int resource,void *out,void*) {
    if(resource==XmNrowColumnType) {assert(w==2);*(unsigned char*)out=type;}
    else {assert(w==1 && resource==XmNmappingDelay);*(int*)out=delay;}
}
struct Timer {
    explicit Timer(const char*) {++live;}
    ~Timer(){--live;}
    void SetTimeout(unsigned n){deadline=n;}
    void Start(){++starts;}
};
static int XtAppPending(int) {assert(display && !busy);return pending;}
static int native_pending_probe();
static void XtAppProcessEvent(int,int mask) {
    assert(busy && !native_pending_probe() && (pending&mask));
    processed|=pending&mask;
    pending&=~mask;
}
static void drain_menus251(){assert(busy);++drains;}
''' +wake+events+r'''
static int native_pending_probe(){return native_pending(0,nullptr);}
int main() {
    XEvent e{EnterNotify};
    type=XmMENU_BAR;delay=180;sensitive=1;
    cascade_enter251(1,nullptr,&e,nullptr);
    type=XmMENU_PULLDOWN;delay=0;
    cascade_enter251(1,nullptr,&e,nullptr);
    delay=180;sensitive=0;
    cascade_enter251(1,nullptr,&e,nullptr);
    sensitive=1;e.type=8;
    cascade_enter251(1,nullptr,&e,nullptr);
    assert(!live && !starts);
    e.type=EnterNotify;
    cascade_enter251(1,nullptr,&e,nullptr);
    assert(live==1 && starts==1 && deadline==181);
    delay=270;
    cascade_enter251(1,nullptr,&e,nullptr);
    assert(live==1 && starts==2 && deadline==271);
    pending=XtIMTimer|XtIMAlternateInput;
    assert(!native_dispatch(0,nullptr));
    display=1;
    assert(native_dispatch(0,nullptr) && processed==XtIMTimer && !busy);
    assert(!native_dispatch(0,nullptr) && pending==XtIMAlternateInput);
    pending|=XtIMXEvent;
    assert(native_dispatch(0,nullptr) && processed==(XtIMTimer|XtIMXEvent));
    assert(!native_dispatch(0,nullptr) && drains==2 && starts==2);
    native_help_wake251(601);
    assert(live==2 && starts==3 && deadline==601);
    native_cascade_wake251(0);
    native_cascade_wake251(0);
    assert(live==1);
    native_help_wake251(0);
    native_help_wake251(0);
    assert(!live);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    out=Path(tmp)/'events'
    subprocess.run(['c++','-std=c++17','-Werror','-fsanitize=address,undefined',
                    '-x','c++','-','-o',out],input=code,text=True,check=True)
    subprocess.run([out],check=True)
print('Xt timer dispatch, one-shot wake, menu delay, busy guard and teardown passed')
