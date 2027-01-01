# SPDX-License-Identifier: MPL-2.0
"""Exercise the actual nonmodal Xt dispatch and cascade wake with a fake clock."""
from pathlib import Path
import subprocess
import tempfile

here=Path(__file__).resolve().parent
c=(here/'native-panel.c').read_text()
cpp=(here/'native-panel.cxx').read_text()
wake=cpp[cpp.index('static Timer *helpWake251;'):cpp.index('namespace {')]
menu=(here/'native-menu251.inc').read_text()
opening=menu[menu.index('static Widget opening_pane251;'):menu.index('static void clear_entries251(')]
populate=c[c.index('static void fill(Widget'):c.index('extern void native_cascade_wake251')]
events=c[c.index('static void cascade_enter251('):c.index('int native_start(')]
assert 'native_cascade_wake251(0);' in c[c.index('void native_stop('):]
code=r'''
#include <cassert>
#include <cstddef>
#include <cstdlib>
#include <cstdio>
using Cardinal=unsigned;
#define XtFree free
#define XtMalloc malloc
using Widget=int*;
using XtPointer=void*;
using Boolean=int;
using KeySym=int;
enum { QueuedAlready,KeyPress=2,KeyRelease,ButtonPress,NoSymbol=0,
       XK_Alt_L=50,XK_Alt_R,XK_Meta_L,XK_Meta_R };
struct Key { unsigned keycode; KeySym symbol; };
struct XEvent { int type; Key xkey; };
using XmAnyCallbackStruct=struct Reason {XEvent *event;};
static int menuProbe251=1;
enum { ButtonRelease=5,LeaveNotify=8,FocusOut=10,XmNsubMenuId=5,XmNnumChildren=6 };
static int queued;
static XEvent head;
static char stage;
static int XEventsQueued(int,int mode) {assert(mode==QueuedAlready);return queued;}
static void XNextEvent(int,XEvent *out){assert(queued==1);*out=head;--queued;}
static void XPutBackEvent(int,XEvent *in){assert(!queued);head=*in;++queued;}
static KeySym XLookupKeysym(Key *k,int i){assert(!i);return k->symbol;}
static void native_menu_stage251(char value){stage=value;}
enum { EnterNotify=7, XmMENU_BAR=1, XmMENU_PULLDOWN=2, XmNrowColumnType=3,
       XmNmappingDelay=4, XtIMXEvent=1, XtIMTimer=2, XtIMAlternateInput=4 };
static int type,delay,display,ctx,busy,sensitive,pending,drains,processed,live,starts;
static unsigned deadline;
static bool XtIsSensitive(Widget) {return sensitive;}
static Widget XtParent(Widget w) {return w+1;}
static int nodes[13];
static void XtVaGetValues(Widget w,int resource,void *out,void*) {
    if(resource==XmNsubMenuId) {assert(w==nodes+11);*(Widget*)out=nodes+12;}
    else if(resource==XmNnumChildren) {assert(w==nodes+12);*(Cardinal*)out=0;}
    else if(resource==XmNrowColumnType) {assert(w==nodes+2);*(unsigned char*)out=type;}
    else {assert(w==nodes+1 && resource==XmNmappingDelay);*(int*)out=delay;}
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
static int populated;
static void clear_entries251(Widget pane){assert(pane==nodes+12);}
static void native_fill(void*,void* pane){assert(pane==nodes+12);++populated;}
static void manage_entries251(Widget pane,Cardinal n){assert(pane==nodes+12 && n==0);}
''' +wake+opening+populate+events+r'''
static int native_pending_probe(){return native_pending(0,nullptr);}
int main() {
    XEvent e{EnterNotify};
    type=XmMENU_BAR;delay=180;sensitive=1;
    cascade_enter251(nodes+1,nullptr,&e,nullptr);
    type=XmMENU_PULLDOWN;delay=0;
    cascade_enter251(nodes+1,nullptr,&e,nullptr);
    delay=180;sensitive=0;
    cascade_enter251(nodes+1,nullptr,&e,nullptr);
    sensitive=1;e.type=8;
    cascade_enter251(nodes+1,nullptr,&e,nullptr);
    assert(!live && !starts);
    e.type=EnterNotify;
    cascade_enter251(nodes+1,nullptr,&e,nullptr);
    assert(live==1 && starts==1 && deadline==181);
    delay=270;
    cascade_enter251(nodes+1,nullptr,&e,nullptr);
    assert(live==1 && starts==2 && deadline==271);
    pending=XtIMTimer|XtIMAlternateInput;
    assert(!native_dispatch(0,nullptr));
    display=1;
    assert(native_dispatch(0,nullptr) && processed==XtIMTimer && !busy);
    assert(!native_dispatch(0,nullptr) && pending==XtIMAlternateInput);
    pending|=XtIMXEvent;
    assert(native_dispatch(0,nullptr) && processed==(XtIMTimer|XtIMXEvent));
    assert(!native_dispatch(0,nullptr) && drains==2 && starts==2);
    // Simulate both possible connections accepting the opening
    // gesture. No later mnemonic, click or timer may be lost.
    opening_pane251=nodes+12;opening_key251=21;opening_alt251=1;
    // MenuBarSelect invokes fill synchronously before either release.
    fill(nodes+11,nullptr,nullptr);
    assert(populated==1 && opening_pane251==nodes+12);
    assert(!opening_release251());
    head={EnterNotify,{0,0}};queued=1;
    assert(!opening_release251() && queued==1 && head.type==EnterNotify);
    head={KeyRelease,{21,0}};
    assert(opening_release251() && !queued && stage=='I' && opening_pane251==nodes+12);
    head={KeyRelease,{64,XK_Alt_L}};queued=1;
    assert(opening_release251() && !queued && stage=='J' && !opening_pane251);
    opening_pane251=nodes+12;opening_key251=21;opening_alt251=1;
    head={KeyRelease,{66,XK_Meta_R}};queued=1;
    assert(opening_release251() && !queued && stage=='J' && opening_pane251==nodes+12);
    head={KeyRelease,{37,0}};queued=1;
    assert(!opening_release251() && queued && head.xkey.keycode==37);
    head={KeyPress,{21,0}};
    assert(!opening_release251() && queued && head.type==KeyPress && !opening_pane251);
    head={KeyRelease,{21,0}};
    assert(!opening_release251() && queued);
    opening_pane251=nodes+12;opening_key251=21;
    forget_closed251(nodes+10,nullptr,nullptr);assert(opening_pane251==nodes+12);
    queue_closed251(nodes+12,nullptr,nullptr);
    assert(!opening_pane251 && closed_menus251);
    opening_pane251=nodes+12;
    fill(nodes+11,nullptr,nullptr);
    assert(populated==2 && !closed_menus251 && opening_pane251==nodes+12);
    forget_closed251(nodes+12,nullptr,nullptr);
    assert(!opening_pane251);
    opening_pane251=nodes+12;
    forget_opening251(nodes+12);assert(!opening_release251() && queued);
    opening_pane251=nodes+12;head={ButtonPress,{0,0}};
    assert(!opening_release251() && queued && !opening_pane251);
    queued=0;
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
