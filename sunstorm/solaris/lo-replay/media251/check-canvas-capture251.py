# SPDX-License-Identifier: MPL-2.0
"""Exercise the embedded Calc editor and dialog pointer owner on one Xt display."""
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).resolve().parent
canvas = (here/'native-canvas251.inc').read_text()
ops = (here/'native-widgetops251.inc').read_text()
model = (here/'owned251.hxx').read_text()
widget = (here/'widget-owned251.inc').read_text()
assert 'if(&part!=stripCanvas) return part.operate(operation);' in model
assert 'resolve251("sst251_canvas_capture_v1")' in model
assert 'capture(&part.surface->callbacks,operation)' in model
for op in ('GRAB251','HASGRAB251','UNGRAB251'):
    assert 'model->capture251(part,'+op+')' in widget
assert 'return capture_pointer251(w,b->popup,operation);' in ops
code = r"""
#include <assert.h>
#include <stdio.h>
#include "form251.h"
typedef void *Widget,*XtPointer;
typedef unsigned long XtIntervalId;
typedef unsigned short Dimension;
typedef struct {int type,x,y,width,height;} XExposeEvent;
typedef union {int type; XExposeEvent xexpose;} XEvent;
typedef struct {XEvent *event;} XmDrawingAreaCallbackStruct;
enum {Expose=12};
static XtIntervalId serial;
static int queued,painted,again,fw=100,fh=80;
static void (*timer)(XtPointer,XtIntervalId *);
#define XtWidgetToApplicationContext(w) (w)
static XtIntervalId XtAppAddTimeOut(Widget w,int ms,void (*fn)(XtPointer,XtIntervalId *),XtPointer arg) {
    assert(!queued && !ms && arg && w);
    timer=fn;queued=1;
    return serial++;
}
static void XtRemoveTimeOut(XtIntervalId id) {
    assert(queued && id==serial-1);queued=0;
}
enum { False=0, ButtonPressMask=1, ButtonReleaseMask=2, PointerMotionMask=4,
       GrabModeAsync=1, None=0, CurrentTime=0, GrabSuccess=0 };
static int realized, error, attempts, releases;
static Widget held;
#define XtIsRealized(w) realized
#define XtGrabPointer(w,owner,mask,pm,km,confine,cursor,time) grab(w,owner,mask)
static int grab(Widget w,int owner,int mask) {
    assert(!owner && mask==7 && !held);
    attempts++;
    if(!error) held=w;
    return error;
}
static void XtUngrabPointer(Widget w,int time) {
    assert(held==w && !time);
    held=NULL;
    releases++;
}
""" + canvas[canvas.index('static Widget pointer_owner251;'):canvas.index('#include "native-canvas-input251.inc"')] + r"""
static struct canvas_binding251 binding;
#define XtVaGetValues(w,key,value,end) (*(value)=&binding)
#define XmImUnregister(w) assert(0)
""" + canvas[canvas.index('static void detach_canvas251'):canvas.index('/* Per-expose scratch')] + r"""
#undef XtVaGetValues
#define XtVaGetValues(w,k1,p1,k2,p2,k3,p3,k4,p4,k5,p5,k6,p6,last) (*p1=fw,*p2=fh,*p5=8)
#define DefaultDepthOfScreen(w) 8
#define DefaultVisualOfScreen(w) NULL
struct paint_target251 { void *visual; };
struct paint_cache251 { int dummy; };
#define begin_paint251(c) ((void)0)
#define end_paint251(c) ((void)0)
#define paint_at251(...) (++painted)
#define release_canvas251(b) assert(--(b)->refs==1)
""" + canvas[canvas.index('static void expose_canvas251'):canvas.index('static void canvas_input251')] + r"""
#undef XtVaGetValues
#define XtVaGetValues(w,key,value,end) (*(value)=&binding)
""" + canvas[canvas.index('static void flush_canvas251'):canvas.index('static void forget_canvas251')] + r"""
static int x,y,w,h;
static int begin(void *data,int width,int height,int a,int b,int c,int d) {
    assert(width==fw && height==fh);
    x=a;y=b;w=c;h=d;
    if(again) {again=0;canvas_refresh251(data,3,4,5,6);}
    return 1;
}
static void end(void *data) {assert(data);}
static void fire(void) {
    XtIntervalId id=serial-1;
    assert(queued);queued=0;
    timer(&binding,&id);
}
int main(void) {
    int editor,dialog;
    struct canvas251 c={0};
    assert(!sst251_canvas_capture_v1(&c,GRAB251));
    c.widget=&editor;
    binding.surface=&c;
    assert(!sst251_canvas_capture_v1(&c,GRAB251) && !attempts);
    realized=1;
    c.begin=begin;c.end=end;c.data=&editor;binding.refs=1;
    canvas_refresh251(&editor,-20,0,10,10);
    canvas_refresh251(&editor,4,5,-1,8);
    assert(!queued);
    canvas_refresh251(&editor,5,7,10,10);
    canvas_refresh251(&editor,8,5,10,10);
    canvas_refresh251(&editor,-2,30,10,30);
    assert(queued && serial==1 && !painted);
    again=1;fire();
    assert(painted==1 && x==0 && y==5 && w==18 && h==55 && queued);
    fire();
    assert(painted==2 && x==3 && y==4 && w==5 && h==6 && !queued);
    canvas_refresh251(&editor,0,0,0,0);
    fw=120;fh=90;fire();
    assert(painted==3 && w==120 && h==90);
    canvas_refresh251(&editor,100,70,2147483647,35);
    XEvent e={.xexpose={Expose,80,60,20,10}};
    XmDrawingAreaCallbackStruct cb={&e};
    expose_canvas251(&editor,&binding,&cb);
    assert(!queued && painted==4 && x==80 && y==60 && w==40 && h==30);
    canvas_refresh251(&editor,5,8,4,6);
    realized=0;fire();realized=1;
    assert(!binding.pending && painted==4);
    error=1;
    assert(!sst251_canvas_capture_v1(&c,GRAB251));
    assert(!sst251_canvas_capture_v1(&c,HASGRAB251));
    error=0;
    assert(sst251_canvas_capture_v1(&c,GRAB251));
    assert(sst251_canvas_capture_v1(&c,GRAB251) && attempts==2);
    assert(sst251_canvas_capture_v1(&c,HASGRAB251));
    assert(!capture_pointer251(&dialog,0,GRAB251));
    assert(!capture_pointer251(&dialog,0,UNGRAB251));
    assert(sst251_canvas_capture_v1(&c,UNGRAB251) && releases==1);
    assert(!capture_pointer251(&dialog,1,GRAB251));
    assert(capture_pointer251(&dialog,0,GRAB251));
    assert(!sst251_canvas_capture_v1(&c,GRAB251));
    assert(capture_pointer251(&dialog,0,UNGRAB251));
    assert(sst251_canvas_capture_v1(&c,GRAB251));
    canvas_refresh251(&editor,0,0,0,0);
    assert(queued);
    detach_canvas251(&editor);
    assert(!queued && !binding.pending);
    canvas_refresh251(&editor,0,0,0,0);
    assert(!queued && painted==4);
    detach_canvas251(&editor);
    assert(!c.widget && !held && releases==3 && !pointer_owner251);
    assert(!sst251_canvas_capture_v1(&c,HASGRAB251));
    puts("Canvas damage, reentrant redraw, embedded editor capture, Xt denial, repeated grabs, competing dialog and teardown passed");
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'capture'
    subprocess.run(['cc','-I',here,'-std=c99','-Werror','-x','c','-','-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
