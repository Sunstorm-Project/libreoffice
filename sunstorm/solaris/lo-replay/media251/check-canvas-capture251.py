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
typedef void *Widget;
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
int main(void) {
    int editor,dialog;
    struct canvas251 c={0};
    assert(!sst251_canvas_capture_v1(&c,GRAB251));
    c.widget=&editor;
    binding.surface=&c;
    assert(!sst251_canvas_capture_v1(&c,GRAB251) && !attempts);
    realized=1;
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
    detach_canvas251(&editor);
    detach_canvas251(&editor);
    assert(!c.widget && !held && releases==3 && !pointer_owner251);
    assert(!sst251_canvas_capture_v1(&c,HASGRAB251));
    puts("Embedded editor capture, Xt denial, repeated grabs, competing dialog and teardown passed");
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'capture'
    subprocess.run(['cc','-I',here,'-std=c99','-Werror','-x','c','-','-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)

# The embedded drawing area has no dialog binding. Exercise its actual
# focus route, including teardown and an ordinary bound dialog in the same model.
start = model.index('    bool focus251(')
end = model.index('    metric_scope251',start)
code = r"""
#include <cassert>
#include "form251.h"
struct Part251 {
    bool visible=true,enabled=true;
    struct { bool canFocus=true; } ops;
    int last=-1;
    int operate(int operation) {last=operation;return 1;}
};
struct Host {
    bool disposed=false,focused=false,child=false;
    bool isDisposed() const {return disposed;}
    bool HasFocus() const {return focused;}
    bool HasChildPathFocus() const {return child || focused;}
    void GrabFocus() {focused=true;}
};
struct Model {
    Host* strip;
    Part251* stripCanvas;
""" + model[start:end] + r"""
};
int main(){
    Part251 editor,dialog;
    Host host;
    Model m{nullptr,&editor};
    assert(!m.focus251(editor,FOCUS251));
    m.strip=&host;
    assert(m.focus251(dialog,FOCUS251) && dialog.last==FOCUS251);
    assert(!host.focused && !m.focus251(editor,HASFOCUS251));
    host.child=true;
    assert(m.focus251(editor,HASCHILDFOCUS251) && !m.focus251(editor,HASFOCUS251));
    for(bool* flag:{&editor.visible,&editor.enabled,&editor.ops.canFocus}){
        *flag=false;
        assert(!m.focus251(editor,FOCUS251) && !host.focused);
        *flag=true;
    }
    assert(m.focus251(editor,FOCUS251) && m.focus251(editor,HASFOCUS251));
    host.disposed=true;
    assert(!m.focus251(editor,HASFOCUS251) && !m.focus251(editor,FOCUS251));
    assert(editor.last==-1);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'focus'
    subprocess.run(['c++','-I',here,'-std=c++20','-include','initializer_list','-Werror',
                    '-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
