# SPDX-License-Identifier: MPL-2.0
"""Check keyboard propagation on passive Xt scrollbars, toolbars and navigation buttons."""
from pathlib import Path
import os
import subprocess
import tempfile

native = Path(__file__).with_name('native-scroll251.inc').read_text()
start = native.index('static int pass_editor_keys251(')
end = native.index('static void scroll_changed(', start)
creation = native[native.index('XtRealizeWidget(item->shell)'):native.index('XReparentWindow(display,XtWindow(item->shell),s->parent')]
for target in ('bar', 'shell'):
    if creation.count('!pass_editor_keys251(item->' + target + ')') != 1:
        raise ValueError('missing keyboard propagation on ' + target)
panel = Path(__file__).with_name('native-panel.c').read_text()
for requirement in ('"tools",xmBulletinBoardWidgetClass,toolbar,',
                    'XtAddCallback(shell,XmNdestroyCallback,destroy_toolbar251,(XtPointer)toolbar)',
                    'Widget toolbar=XtParent(tools);',
                    'XReparentWindow(display,XtWindow(toolbar),parent,x,y+menuHeight)',
                    'XMoveResizeWindow(display,XtWindow(shell),x,y,width,menuHeight)',
                    'XMoveResizeWindow(display,XtWindow(toolbar),x,y+menuHeight,width,height)',
                    'XtMapWidget(toolbar);'):
    if panel.count(requirement)!=1:
        raise ValueError('review passive toolbar ancestry and layout: '+requirement)
strip = Path(__file__).with_name('native-strip251.inc').read_text()
for block, targets in [
        (panel.split('int native_place(',1)[1], ('tools','toolbar')),
        (panel.split('int native_dock(',1)[1], ('box','shell')),
        (strip.split('XtRealizeWidget(k->shell)',1)[1], ('k->button','k->shell'))]:
    if 'tools' in targets or 'box' in targets:
        setup=block.split('XtMapWidget(shell)',1)[0].split('position_tools251(&layout);',1)[1]
    else:
        setup=block.split('XReparentWindow(',1)[0]
    for target in targets:
        if setup.count('!pass_editor_keys251('+target+')')!=1:
            raise ValueError('missing passive key propagation on '+target)
    if 'pass_editor_keys251(menu)' in setup:
        raise ValueError('menu keyboard navigation belongs to Motif')
code = r"""
#include <assert.h>
typedef int Widget, Window;
enum {KeyPressMask=1, KeyReleaseMask=2, CWEventMask=16, CWDontPropagate=32};
typedef struct { long your_event_mask, do_not_propagate_mask; } XWindowAttributes;
typedef struct { long event_mask, do_not_propagate_mask; } XSetWindowAttributes;
static int display=42, writes;
static long subscribed,blocked;
static Window XtWindow(Widget w) {return w+10;}
static int XGetWindowAttributes(int d,Window w,XWindowAttributes* a) {
    assert(d==42);
    if(w!=11) return 0;
    a->your_event_mask=subscribed;
    a->do_not_propagate_mask=blocked;
    return 1;
}
static void XChangeWindowAttributes(int d,Window w,int mask,XSetWindowAttributes* a) {
    assert(d==42 && w==11 && mask==(CWEventMask|CWDontPropagate));
    assert(a->event_mask==subscribed-(subscribed%4));
    assert(a->do_not_propagate_mask==blocked-(blocked%4));
    ++writes;
}
""" + native[start:end] + r"""
int main(void) {
    assert(!pass_editor_keys251(2) && writes==0);
    for(subscribed=0;subscribed<256;++subscribed)
        for(blocked=0;blocked<256;++blocked)
            assert(pass_editor_keys251(1));
    assert(writes==65536);
    return 0;
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'scroll-input'
    subprocess.run([os.getenv('CC','cc'),'-std=c99','-Wall','-Wextra','-Werror','-x','c','-','-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
