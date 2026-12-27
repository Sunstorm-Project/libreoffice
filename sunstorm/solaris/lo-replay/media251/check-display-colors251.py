# SPDX-License-Identifier: MPL-2.0
"""Compare X11 allocation requests in the actual SalColormap constructor."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

transform = runpy.run_path(str(Path(__file__).with_name('display-colors251.py')))['transform']
source = (Path(sys.argv[1])/'vcl/unx/generic/app/saldisp.cxx').read_text()


def method(text, marker):
    first = text.index(marker)
    return text[first:text.index('\n}', first)+2]


def constructor(text):
    return method(text, 'SalColormap::SalColormap( const SalX11Display*')


trial = transform(source)
try:
    transform(source.replace('GetXPixels( aColor, 0, 0, b );','GetXPixels( aColor, 0, b, b );'))
except ValueError:
    pass
else:
    raise ValueError('accepted a changed color ramp')
cairo = (Path(sys.argv[2])/'src/cairo-xlib-visual.c').read_text()
sizes = (Path(sys.argv[2])/'src/cairo-xlib-private.h').read_text().splitlines()
if '#define CUBE_SIZE 6' not in sizes or '#define RAMP_SIZE 16' not in sizes:
    raise ValueError('review Cairo palette dimensions')
init = cairo[cairo.index('    for (i = 0; i < CUBE_SIZE; i++)'):cairo.index('    info = _cairo_calloc')]
allocate = cairo[cairo.index('    for (gray = 0; gray < RAMP_SIZE; gray++)'):cairo.index('  DONE_ALLOCATE:')]
probe = r'''
#include <cassert>
#include <vector>
#include <algorithm>
#include <cstdio>
using sal_Int64 = long long;
using SalX11Screen = int;
using Colormap = int;
constexpr int PseudoColor = 3;
struct XColor { unsigned short red,green,blue; unsigned long pixel=0; int flags,pad; };
struct Visual {
    int kind;
    int GetDepth() const {return 8;}
    int GetClass() const {return kind;}
};
struct SalX11Display { Visual GetVisual(int screen) const { return {screen}; } };
static int policy;
static std::vector<unsigned> requests, cells;
static unsigned capacity;
bool XAllocColor(int,int,XColor* color) {
    requests.push_back((color->red>>8)*65536u+(color->green>>8)*256u+(color->blue>>8));
    if (policy==3) {
        auto found=std::find(cells.begin(),cells.end(),requests.back());
        color->pixel=found-cells.begin();
        if (found!=cells.end()) return true;
        if (cells.size()==capacity) return false;
        cells.push_back(requests.back());
        return true;
    }
    color->pixel=policy&1;
    return requests.size()<=2 || policy!=2;
}
static void cairoPalette() {
    constexpr int CUBE_SIZE=6, RAMP_SIZE=16;
    int dpy=1,colormap=1,gray,red,green,blue,i;
    unsigned short cube_index_to_short[CUBE_SIZE], ramp_index_to_short[RAMP_SIZE];
    XColor color;
''' + init + allocate + r'''
DONE_ALLOCATE:
    return;
}
'''
declaration = r'''
struct SalColormap {
    const SalX11Display* m_pDisplay;
    Colormap m_hColormap;
    Visual m_aVisual;
    unsigned long m_nWhitePixel,m_nBlackPixel;
    sal_Int64 m_nUsed;
    int GetXDisplay() const {return 1;}
    bool GetXPixel(XColor&,int,int,int) const;
    bool GetXPixels(XColor&,int,int,int) const;
    SalColormap(const SalX11Display*,Colormap,SalX11Screen);
};
'''
methods = method(source, 'inline bool SalColormap::GetXPixel(')+method(source,'bool SalColormap::GetXPixels(')
for name, text in [('Original',source),('Current',trial)]:
    probe += '\nnamespace '+name+' {\n'+declaration
    probe += methods+'\n'+constructor(text)+'\n}\n'
probe += r'''
int main() {
    SalX11Display server;
    policy=3;
    for (unsigned limit : {2,32,64,128,192,224,256}) {
        capacity=limit;
        cells.clear();requests.clear();
        Original::SalColormap old(&server,1,PseudoColor);
        cairoPalette();
        auto prior=requests.size();
        cells.clear();requests.clear();
        Current::SalColormap current(&server,1,PseudoColor);
        auto sal=requests.size();
        cairoPalette();
        assert(requests.size()<prior && cells.size()<=limit);
        std::printf("simulated cells %u combined before %zu after %zu (VCL %zu)\n",
                    limit,prior,requests.size(),sal);
    }
    for (int kind: {PseudoColor,4})
        for (policy=0;policy<3;++policy) {
            requests.clear();
            Original::SalColormap old(&server,1,kind);
            auto baseline=requests;
            requests.clear();
            Current::SalColormap current(&server,1,kind);
            assert(old.m_nUsed==current.m_nUsed && old.m_nBlackPixel==current.m_nBlackPixel
                && old.m_nWhitePixel==current.m_nWhitePixel);
            assert(requests.size()==(kind==PseudoColor?(policy==0?26:14):2));
            assert(baseline.size()==requests.size()+(kind==PseudoColor?272*(policy==0?2:1):0));
            for(unsigned i=0;i<requests.size();++i) assert(requests[i]==baseline[i]);
            std::printf("visual %d policy %d before %zu after %zu\n",kind,policy,baseline.size(),requests.size());
        }
}
'''
with tempfile.TemporaryDirectory() as scratch:
    exe = Path(scratch)/'colors'
    subprocess.run(['clang++','-std=c++20','-Wall','-Werror','-fsanitize=address,undefined',
                    '-x','c++','-','-o',exe],input=probe,text=True,check=True)
    subprocess.run([exe],check=True)
