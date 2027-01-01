# SPDX-License-Identifier: MPL-2.0
"""Check the actual private wrapper and its serial reader with a mock screen."""
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

here=Path(__file__).resolve().parent
reader=runpy.run_path(str(here.parent/'ss2-16/exercise-documents251.py'))['clip_records']
with tempfile.TemporaryDirectory() as directory:
    root=Path(directory)
    (root/'headless').mkdir()
    (root/'cairo-xlib.h').touch()
    (root/'headless/CairoCommon.hxx').write_text(r"""
#include <vector>
#include <cassert>
enum class SalInvert { Normal };
namespace tools {
struct Rectangle {
    long l,t,r,b;
    long Left() const {return l;}
    long Top() const {return t;}
    long Right() const {return r;}
    long Bottom() const {return b;}
};
}
struct Region {
    std::vector<tools::Rectangle> rects;
    bool IsEmpty() const {return rects.empty();}
    void GetRegionRectangles(std::vector<tools::Rectangle>& out) const {out=rects;}
};
struct CairoCommon {int* m_pSurface; Region m_aClipRegion;};
constexpr int CAIRO_SURFACE_TYPE_XLIB=1;
int cairo_surface_get_type(int*) {return 1;}
int cairo_xlib_surface_get_width(int*) {return 1142;}
int cairo_xlib_surface_get_height(int*) {return 870;}
""")
    (root/'test.cxx').write_text(r"""
#include "clip-probe.cxx"
int calls;
extern "C" void __real__ZN11CairoCommon6invertEllll9SalInvertb(
    CairoCommon* c,long x,long y,long w,long h,SalInvert flags,bool aa)
{
    assert(c && x==252 && y==213 && w==2 && h==17 && flags==SalInvert::Normal && !aa);
    ++calls;
}
int main() {
    if (std::getenv("SST251_CLIP_LIVE")) assert(dup2(1,4)==4);
    int surface=0;
    CairoCommon c{&surface,{}};
    auto blink=[&] {
        __wrap__ZN11CairoCommon6invertEllll9SalInvertb(&c,252,213,2,17,SalInvert::Normal,false);
    };
    c.m_aClipRegion.rects={{0,0,500,214},{253,215,500,400}};
    for (int i=0; i<1000; ++i) blink();
    c.m_aClipRegion.rects[1].l=252;
    blink();
    c.m_aClipRegion.rects={{0,0,252,500}};
    blink();
    c.m_aClipRegion.rects.clear();
    blink();
    assert(calls==1003);
}
""")
    exe=root/'test'
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-I',here,'-I',root,
                    root/'test.cxx','-o',exe],check=True)
    env=os.environ.copy()
    env.pop('SST251_CLIP_TRACE',None)
    env.pop('SST251_CLIP_LIVE',None)
    assert not subprocess.run([exe],check=True,env=env,capture_output=True).stderr
    env['SST251_CLIP_TRACE']='1'
    data=subprocess.run([exe],check=True,env=env,capture_output=True).stderr
    records=reader(b'clip-start-01234567\n'+data+b'clip-end-01234567\n','01234567')
    assert [r['column_masks'] for r in records]==[[3,131071],[131071,131071],[131071,0],[0,0]]
    assert [r['rectangles'] for r in records]==[2,2,1,0]
    assert [r['call'] for r in records]==[1,1001,1002,1003]
    env['SST251_CLIP_LIVE']='1'
    live=subprocess.run([exe],check=True,env=env,capture_output=True)
    assert live.stdout==data and not live.stderr
    assert reader(b'clip-start-01234567\n'+live.stdout,'01234567',partial=True)==records
    print('1003 inversions preserved, right-edge clipping, live and deferred recording checked')
