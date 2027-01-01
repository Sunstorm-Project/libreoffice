// SPDX-License-Identifier: MPL-2.0
// Private SS2 history diagnostics. Never linked by a release build.
#include <headless/CairoCommon.hxx>
#include <cairo-xlib.h>
#include <cstdio>
#include <charconv>
#include <cstdlib>
#include <vector>
#include <unistd.h>

extern "C" void __real__ZN11CairoCommon6invertEllll9SalInvertb(
    CairoCommon*, long, long, long, long, SalInvert, bool);

extern "C" void __wrap__ZN11CairoCommon6invertEllll9SalInvertb(
    CairoCommon* c, long x, long y, long w, long h, SalInvert flags, bool aa)
{
    static const bool trace = std::getenv("SST251_CLIP_TRACE") != nullptr;
    static const bool live = trace && std::getenv("SST251_CLIP_LIVE") != nullptr;
    struct Sample {
        long x,y,w,h;
        int sw,sh;
        unsigned count;
        unsigned long rows[4];
        bool operator==(const Sample&) const = default;
    };
    static Sample previous{};
    static unsigned seq = 0, calls = 0;
    if (trace && w > 0 && w <= 4 && h > 0 && h <= 32 && seq < 256)
    {
        std::vector<tools::Rectangle> rects;
        if (!c->m_aClipRegion.IsEmpty())
            c->m_aClipRegion.GetRegionRectangles(rects);
        ++calls;
        auto* s = c->m_pSurface;
        const bool xl = s && cairo_surface_get_type(s) == CAIRO_SURFACE_TYPE_XLIB;
        Sample sample{x,y,w,h,xl ? cairo_xlib_surface_get_width(s) : -1,
                            xl ? cairo_xlib_surface_get_height(s) : -1,unsigned(rects.size()),{}};
        // A selection can clip just the right edge. Capture all columns,
        // plus the call number to recover blink parity between transitions.
        for (long j = 0; j < w; ++j)
            for (long i = 0; i < h; ++i)
                for (const auto& r : rects)
                    if (x+j >= r.Left() && x+j <= r.Right() && y+i >= r.Top() && y+i <= r.Bottom())
                    {
                        sample.rows[j] |= 1UL << i;
                        break;
                    }
        // A long idle blink must not crowd later edits out of the trace.
        if (!(sample == previous))
        {
            previous = sample;
            // No additional libc imports on Solaris 2.5.1. Encode
            // bounded decimal geometry and eight hex digits per mask.
            char line[256] = "clip251";
            char* at = line + 7;
            auto field = [&](auto value) {
                *at++ = ' ';
                auto result = std::to_chars(at,line+sizeof(line)-40,value);
                at = result.ptr;
                return result.ec == std::errc{};
            };
            if (field(++seq) && field(x) && field(y) && field(w) && field(h)
                && field(sample.sw) && field(sample.sh) && field(sample.count) && field(calls))
            {
                for (auto mask : sample.rows)
                {
                    *at++ = ' ';
                    for (int shift=28; shift>=0; shift-=4)
                        *at++ = "0123456789abcdef"[(mask >> shift) & 15];
                }
                *at++ = '\n';
                *at = 0;
                if (!live) std::fputs(line,stderr);
                else if (write(4,line,at-line)!=at-line)
                    std::fputs("clip trace write failed\n",stderr);
            }
            else std::fputs("clip trace overflow\n",stderr);
        }
    }
    __real__ZN11CairoCommon6invertEllll9SalInvertb(c,x,y,w,h,flags,aa);
}
