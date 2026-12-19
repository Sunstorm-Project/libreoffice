// Stand-ins record X protocol requests, not screen rendering.
#include <cassert>
#include <vector>
struct Display {};
struct Visual { unsigned long visualid = 5; };
struct Screen { Visual visual; unsigned long map = 7; };
using Colormap = unsigned long;
struct XRectangle { short x,y; unsigned short width,height; };
struct XGCValues { unsigned long foreground; int graphics_exposures; };
using GC = XGCValues*;
constexpr int True=1, False=0, GCForeground=1, GCGraphicsExposures=2, Unsorted=0;
constexpr int CAIRO_SURFACE_TYPE_XLIB=8;
enum class PaintMode { Over, Xor };
struct Color {
    int alpha=255, red=10;
    int GetAlpha() const { return alpha; }
    int GetRed() const { return red; }
    int GetGreen() const { return 20; }
    int GetBlue() const { return 30; }
};
struct X11Common {
    Display* display;
    unsigned long drawable;
    Screen* m_pColormap;
    Display* GetXDisplay() const { return display; }
    unsigned long GetDrawable() const { return drawable; }
    const X11Common& GetColormap() const { return *this; }
    unsigned long GetXColormap() const { return m_pColormap->map; }
};
struct Surface {
    Display* display;
    Screen* screen;
    unsigned long drawable;
    int depth=8;
    double offset=0, scale=1;
    int flushed=0, dirty=0;
};
namespace tools {
struct Rectangle {
    long x,y,w,h;
    long Left() const { return x; }
    long Top() const { return y; }
    long GetWidth() const { return w; }
    long GetHeight() const { return h; }
};
}
struct Region {
    std::vector<tools::Rectangle> rectangles;
    bool IsEmpty() const { return rectangles.empty(); }
    void GetRegionRectangles(std::vector<tools::Rectangle>& out) const { out=rectangles; }
};
struct CairoCommon {
    Surface* m_pSurface;
    Region m_aClipRegion{};
    PaintMode m_ePaintMode=PaintMode::Over;
    double m_fScale=1;
};
struct SalTwoRect {
    long mnSrcX, mnSrcY, mnSrcWidth, mnSrcHeight, mnDestX, mnDestY, mnDestWidth, mnDestHeight;
};
int cairo_surface_status(Surface*) { return 0; }
int cairo_surface_get_type(Surface*) { return CAIRO_SURFACE_TYPE_XLIB; }
int cairo_xlib_surface_get_depth(Surface* s) { return s->depth; }
unsigned long cairo_xlib_surface_get_drawable(Surface* s) { return s->drawable; }
Display* cairo_xlib_surface_get_display(Surface* s) { return s->display; }
Visual* cairo_xlib_surface_get_visual(Surface* s) { return &s->screen->visual; }
Screen* cairo_xlib_surface_get_screen(Surface* s) { return s->screen; }
int cairo_xlib_surface_get_width(Surface*) { return 1152; }
int cairo_xlib_surface_get_height(Surface*) { return 900; }
void cairo_surface_get_device_scale(Surface* s,double* x,double* y) { *x=*y=s->scale; }
void cairo_surface_get_device_offset(Surface* s,double* x,double* y) { *x=*y=s->offset; }
void cairo_surface_flush(Surface* s) { ++s->flushed; }
void cairo_surface_mark_dirty_rectangle(Surface* s,long,long,long,long) { ++s->dirty; }
Visual* DefaultVisualOfScreen(Screen* s) { return &s->visual; }
unsigned long DefaultColormapOfScreen(Screen* s) { return s->map; }
extern "C" int rolePixel251(Colormap map,unsigned r,unsigned g,unsigned b,unsigned long* pixel) {
    *pixel=91;
    return map==7 && r==10 && g==20 && b==30;
}
int live, copies, fills, clips, exposures;
GC XCreateGC(Display*,unsigned long,int mask,XGCValues* values) {
    assert(mask==(GCForeground|GCGraphicsExposures));
    ++live;
    return new XGCValues(*values);
}
void XFreeGC(Display*,GC gc) { --live; delete gc; }
void XSetClipRectangles(Display*,GC,int,int,XRectangle* box,int n,int) {
    assert(n==2 && box[0].width==6 && box[1].x==10);
    ++clips;
}
void XCopyArea(Display*,unsigned long src,unsigned long dest,GC gc,long,long,long,long,long,long) {
    assert((src==dest)==bool(gc->graphics_exposures));
    exposures+=gc->graphics_exposures;
    ++copies;
}
void XFillRectangle(Display*,unsigned long,GC gc,long,long,long,long) {
    assert(!gc->graphics_exposures && gc->foreground==91);
    ++fills;
}
#include "indexed-draw251.inc"

int main() {
    Display display;
    Screen screen, other;
    other.map=8;
    Surface source{&display,&screen,1}, dest{&display,&screen,2};
    X11Common sx{&display,1,&screen}, dx{&display,2,&screen};
    CairoCommon s{&source}, d{&dest};
    SalTwoRect r{0,0,32,64,1,1,32,64};
    auto copy=[&] { return indexedCopy251(d,dx,s,sx,r,false); };
    assert(copy() && copies==1 && !clips && !live);
    d.m_aClipRegion.rectangles={{0,0,6,4},{10,10,3,3}};
    assert(indexedCopy251(d,dx,d,dx,r,true));
    assert(copies==2 && exposures==1 && clips==1 && !live);
    assert(indexedFill251(d,dx,Color{},1,1,1,1));
    assert(fills==1 && clips==2 && !live);
    assert(!indexedFill251(d,dx,Color{128},1,1,1,1));
    assert(!indexedFill251(d,dx,Color{255,15},1,1,1,1));
    d.m_ePaintMode=PaintMode::Xor;
    assert(!indexedFill251(d,dx,Color{},1,1,20,20));
    d.m_ePaintMode=PaintMode::Over;
    sx.m_pColormap=&other; assert(!copy()); sx.m_pColormap=&screen;
    source.depth=24; assert(!copy()); source.depth=8;
    source.offset=0.5; assert(!copy()); source.offset=0;
    dest.scale=2; assert(!copy()); dest.scale=1;
    r.mnDestWidth=31; assert(!copy()); r.mnDestWidth=32;
    r.mnSrcX=1121; assert(!copy()); r.mnSrcX=0;
    r.mnDestX=32768; assert(!copy()); r.mnDestX=1;
    d.m_aClipRegion.rectangles.resize(257);
    assert(!copy() && !live);
    assert(source.dirty==0 && dest.dirty==3 && copies==2 && fills==1);
}
