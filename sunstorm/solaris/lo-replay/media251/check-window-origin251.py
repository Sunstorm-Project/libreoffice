# SPDX-License-Identifier: MPL-2.0
"""Exercise the CDE frame walk with reparented and bare shells."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

source=Path(__file__).with_name('native-window251.inc').read_text()
helper=source[source.index('static int frame_origin251'):source.index('static int invoke_window251')]
test=r"""
#include <assert.h>
#include <stddef.h>
typedef unsigned long Window;
typedef struct { int x,y; } XWindowAttributes;
static int display,fail,allocated,freed;
static Window parents[]={0,0,1,2,3},child;
static int XQueryTree(int d,Window w,Window *root,Window *parent,Window **children,unsigned *count) {
    if (fail==1) return 0;
    *root=1;*parent=parents[w];*count=1;*children=&child;allocated++;
    return 1;
}
static void XFree(Window *p) {assert(p==&child);freed++;}
static int XGetWindowAttributes(int d,Window w,XWindowAttributes *a) {
    if(fail==2) return 0;
    a->x=w==2?316:321;
    a->y=w==2?110:134;
    return 1;
}
"""+helper+r"""
int main(void) {
    int x=0,y=0;
    for(int i=0;i<3;i++) {
        assert(frame_origin251(4,&x,&y));
        assert(x==316 && y==110);
    }
    parents[4]=1;
    assert(frame_origin251(4,&x,&y) && x==321 && y==134);
    parents[4]=0;
    assert(!frame_origin251(4,&x,&y));
    parents[4]=4;
    assert(!frame_origin251(4,&x,&y));
    parents[4]=2;
    for(fail=1;fail<=2;fail++) {
        assert(!frame_origin251(4,&x,&y) && x==321 && y==134);
    }
    assert(allocated==freed);
}
"""
with TemporaryDirectory() as tmp:
    path=Path(tmp)
    (path/'test.c').write_text(test)
    subprocess.run(['cc','-std=c99','-Wall','-Werror','test.c','-o','test'],cwd=path,check=True)
    subprocess.run(['./test'],cwd=path,check=True)
print('Frame position, repeated placement, bare window, failure and XFree checks passed')
