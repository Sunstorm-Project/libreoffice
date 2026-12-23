# SPDX-License-Identifier: MPL-2.0
"""Compile the actual X11 target calculation with deterministic root properties."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

apply = runpy.run_path(str(Path(__file__).with_name('maximize251.py')))['apply']
text = Path(sys.argv[1]).read_text()
start = '        AbsoluteScreenPixelSize aScreenSize('
end = '        AbsoluteScreenPixelRectangle aRestore('


def block(s):
    a = s.index(start, s.index('void WMAdaptor::maximizeFrame('))
    return s[a:s.index(end, a)]


candidate = apply(text)
for bad in (candidate, text+text):
    try:
        apply(bad)
    except ValueError:
        continue
    raise ValueError('changed input accepted')
prefix = r'''
#include <cassert>
#include <cstdio>
#include <vector>
using Atom = int;
enum { False=0, True=1, Success=0, None=0 };
struct P {
    int x=0, y=0;
    int X() const { return x; }
    int Y() const { return y; }
    void operator+=(P p) { x+=p.x; y+=p.y; }
    void operator-=(P p) { x-=p.x; y-=p.y; }
};
struct S {
    int w,h;
    int Width() const { return w; }
    int Height() const { return h; }
};
struct R {
    P p;
    S s;
    bool IsEmpty() const { return !s.w || !s.h; }
    P TopLeft() const { return p; }
    S GetSize() const { return s; }
    bool Contains(P) const { return true; }
    int Left() const { return p.x; }
    int Top() const { return p.y; }
    int GetWidth() const { return s.w; }
    int GetHeight() const { return s.h; }
    void SetSize(S size) { s=size; }
    void SetLeft(int x) { p.x=x; }
    void SetTop(int y) { p.y=y; }
};
using AbsoluteScreenPixelSize=S;
using AbsoluteScreenPixelRectangle=R;
using AbsoluteScreenPixelPoint=P;
struct G {
    int l,t,r,b;
    int width() const {return 500;}
    int height() const {return 400;}
    R posSize() const {return {{111,222},{500,400}};}
    int leftDecoration() const {return l;}
    int rightDecoration() const {return r;}
    int topDecoration() const {return t;}
    int bottomDecoration() const {return b;}
};
struct Frame {
    R maRestorePosSize;
    int GetScreenNumber() const {return 4;}
};
struct Display {
    S screen;
    std::vector<R> monitors;
    int GetRootWindow(int s) {assert(s==4);return 42;}
    S GetScreenSize(int s) const {assert(s==4);return screen;}
    bool IsXinerama() const {return !monitors.empty();}
    const auto& GetXineramaScreens() const {return monitors;}
};
static int m_pDisplay=9, mode, queries, frees;
static unsigned char prop;
Atom XInternAtom(int d,const char*,int only) {
    assert(d==9 && only==True);
    return mode==0 ? None : 35;
}
int XGetWindowProperty(int d,int root,Atom info,int off,int len,int del,Atom req,Atom* type,
                       int* format,unsigned long* items,unsigned long* left,unsigned char** value) {
    assert(d==9 && root==42 && info==35 && req==35 && !off && !len && !del);
    ++queries;
    *type=mode==2 ? None : info;
    *format=mode==3 ? 16 : 32;
    *items=0;
    *left=mode==4 ? 4 : 8;
    *value=&prop;
    return mode==5 ? 1 : Success;
}
void XFree(unsigned char* p){assert(p==&prop);++frees;}
'''
def func(name, source):
    return ('R '+name+'(G aGeom, Frame* pFrame, Display* m_pSalDisplay, '
            'bool bHorizontal, bool bVertical) {\n'+block(source)+'return aTarget;\n}\n')


main = r'''
int main(){
    Frame f{{{71,82},{615,416}}};
    Display d{{1152,900},{}};
    G sun{4,23,6,7};
    mode=1;
    auto a=old(sun,&f,&d,true,true);
    assert(a.p.x==4 && a.p.y==23 && a.s.w==1125 && a.s.h==870);
    assert(a.p.y+a.s.h+sun.t+sun.b-d.screen.h==23);
    auto b=trial(sun,&f,&d,true,true);
    assert(b.p.x==0 && b.p.y==0 && b.s.w==1142 && b.s.h==870);
    int count=0;
    for(int w : {640,800,1024,1152,1280})
    for(int h : {480,768,900,1024})
    for(int t : {0,12,23,40})
    for(int l : {0,4,8})
    for(int monitor : {0,1})
    for(mode=0;mode<6;++mode)
    for(int axes=1;axes<=3;++axes){
        G g{l,t,l+2,7};
        d.screen={w,h}; d.monitors.clear();
        P p{0,0};
        if(monitor){p={-640,85};d.monitors.push_back({p,{w,h}});}
        auto r=trial(g,&f,&d,axes&1,axes&2);
        assert(r.p.x==((axes&1) ? p.x+(mode==1 ? 0 : l) : 71));
        assert(r.p.y==((axes&2) ? p.y+(mode==1 ? 0 : t) : 82));
        assert(r.s.w==((axes&1) ? w-g.l-g.r : 615));
        assert(r.s.h==((axes&2) ? h-g.t-g.b : 416));
        assert(queries==frees);
        ++count;
    }
    std::printf("%d geometry cases, old overflow 23, new overflow 0 in dtwm model\n",count);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)/'checks'
    subprocess.run(['c++','-std=c++20','-O1','-Wall','-Werror','-x','c++','-','-o',out],
                   text=True,input=prefix+func('old', text)+func('trial',candidate)+main,check=True)
    subprocess.run([out], check=True)
