// SPDX-License-Identifier: MPL-2.0
// Private SS2 history diagnostics. Never linked by a release build.
#include <headless/CairoCommon.hxx>
#include <cairo-xlib.h>
#include <cstdio>
#include <cstdlib>
#include <vector>

extern "C" void __real__ZN11CairoCommon6invertEllll9SalInvertb(
    CairoCommon*, long, long, long, long, SalInvert, bool);

extern "C" void __wrap__ZN11CairoCommon6invertEllll9SalInvertb(
    CairoCommon* c, long x, long y, long w, long h, SalInvert flags, bool aa)
{
    static const bool trace = std::getenv("SST251_CLIP_TRACE") != nullptr;
    struct Sample {
        long x,y,w,h;
        int sw,sh;
        unsigned count;
        unsigned long rows;
        bool operator==(const Sample&) const = default;
    };
    static Sample previous{};
    static unsigned seq = 0;
    if (trace && w > 0 && w <= 4 && h > 0 && h <= 32 && seq < 256)
    {
        std::vector<tools::Rectangle> rects;
        if (!c->m_aClipRegion.IsEmpty())
            c->m_aClipRegion.GetRegionRectangles(rects);
        // Bit zero represents the top row on the first caret column.
        unsigned long rows = 0;
        for (long i = 0; i < h; ++i)
            for (const auto& r : rects)
                if (x >= r.Left() && x <= r.Right() && y+i >= r.Top() && y+i <= r.Bottom())
                {
                    rows |= 1UL << i;
                    break;
                }
        auto* s = c->m_pSurface;
        const bool xl = s && cairo_surface_get_type(s) == CAIRO_SURFACE_TYPE_XLIB;
        const Sample sample{x,y,w,h,xl ? cairo_xlib_surface_get_width(s) : -1,
                            xl ? cairo_xlib_surface_get_height(s) : -1,unsigned(rects.size()),rows};
        // A long idle blink must not crowd later edits out of the trace.
        if (!(sample == previous))
        {
            previous = sample;
            std::fprintf(stderr, "clip251 %u %ld %ld %ld %ld %d %d %u %08lx\n",
                         ++seq, x, y, w, h, sample.sw, sample.sh, sample.count, rows);
        }
    }
    __real__ZN11CairoCommon6invertEllll9SalInvertb(c,x,y,w,h,flags,aa);
}
