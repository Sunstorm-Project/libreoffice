"""Exercise Writer's actual scroll dispatch and paint ordering outside the guest."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile


def dispatch(src):
    method = src.split('void SwViewShell::VisPortChgd(', 1)[1].split(
        'bool SwViewShell::SmoothScroll(', 1)[0]
    begin = method.index('SwPostItMgr* pPostItMgr = GetPostItMgr();')
    first = method.index(';', begin) + 1
    scroll = method.index('//Calculate amount to be scrolled.', first)
    origin = method.index('        GetWin()->SetMapMode( aMapMode );', scroll)
    draw = method.index('    if ( HasDrawView() )', origin)
    after = method.index('    }', draw) + 5
    end = method.index('    if ( pPostItMgr )', after)
    # Retain the decision, origin change, invalidation and delivery. Record
    # entry into the original scroll path without simulating X or layout.
    return (method[first:scroll] + 'scrolled = true;\n    }\n'
            '    if (!comphelper::LibreOfficeKit::isActive()) {\n'
            + method[origin:draw] + method[after:end])


fixture = r"""
#include <cstdlib>
#include <cstdio>
#include <initializer_list>
struct Rect {
    int x=0, y=0, w=765, h=740;
    int Left() const {return x;}
    int Top() const {return y;}
    int Height() const {return h;}
    int Width() const {return w;}
    Rect SVRect() const {return *this;}
    void SetBottom(int) {}
};
namespace tools {using Rectangle=Rect;}
namespace comphelper::LibreOfficeKit {
    bool tiled=false;
    bool isActive() {return tiled;}
}
struct View {
    Rect aPrevArea, area;
    bool smooth=false, buffered=false, bFull=false, mnLockPaint=false;
    bool mbPaintWorks=true, mnStartAction=false, mbPaintInProgress=false;
    bool scrolled=false, origin=false, invalidated=false, delivered=false;
    View *GetWin() {return this;}
    View *GetViewOptions() {return this;}
    Rect VisArea() const {return area;}
    bool IsSmoothScroll() const {return smooth;}
    bool SupportsDoubleBuffering() const {return buffered;}
    void SetMapMode(int) {origin=true;}
    void Invalidate() {invalidated=origin;}
    void Invalidate(Rect) {}
    void PaintImmediately() {delivered=true;}
    void move() {
        int aMapMode=0;
        bool &bScrolled=scrolled;
        (void)bScrolled;
        DISPATCH
    }
};
int main() {
    unsigned checked=0;
    for (int dy : {-658,-741,-740,-371,-370,-1,1,370,371,658,740,741}) {
        for (int mode=0; mode<12; ++mode) {
            View v;
            v.aPrevArea.y=750;
            v.area.y=750+dy;
            v.mnStartAction=mode==1;
            v.mbPaintWorks=mode!=2;
            v.mbPaintInProgress=mode==3;
            v.smooth=mode==4;
            v.buffered=mode==5;
            v.mnLockPaint=mode==6;
            v.area.x=mode==7;
            v.area.w+=mode==8;
            v.area.h+=mode==9;
            comphelper::LibreOfficeKit::tiled=mode==10;
            v.bFull=mode==11;
            v.move();
            bool jump=(dy>370 || dy< -370) && mode<4;
            if (v.scrolled!=(!jump && !v.bFull) || v.invalidated!=jump ||
                v.delivered!=(!jump || mode==0)) {
                std::fprintf(stderr,"incorrect dispatch dy=%d mode=%d scroll=%d damage=%d paint=%d\n",
                    dy,mode,v.scrolled,v.invalidated,v.delivered);
                return 1;
            }
            ++checked;
        }
    }
    std::printf("%u Writer viewport dispatch cases passed\n",checked);
}
"""

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'viewport'
        code = fixture.replace('DISPATCH', dispatch(Path(sys.argv[1]).read_text()))
        subprocess.run([os.getenv('CXX', 'c++'), '-std=c++17', '-Wall', '-Wextra',
                        '-Werror', '-x', 'c++', '-', '-o', exe], input=code,
                       text=True, check=True)
        sys.exit(subprocess.run([exe]).returncode)
