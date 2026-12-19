// Xlib path for opaque CDE pixels and unscaled 8-bit drawable transfers.
extern "C" int rolePixel251(Colormap,unsigned,unsigned,unsigned,unsigned long*);

namespace {
bool indexedSurface251(const CairoCommon& common, const X11Common& x)
{
    auto* s = common.m_pSurface;
    if (!s || !x.m_pColormap || common.m_fScale != 1 || cairo_surface_status(s)
        || cairo_surface_get_type(s) != CAIRO_SURFACE_TYPE_XLIB
        || cairo_xlib_surface_get_depth(s) != 8
        || cairo_xlib_surface_get_drawable(s) != x.GetDrawable()
        || cairo_xlib_surface_get_display(s) != x.GetXDisplay())
        return false;
    double u, v;
    cairo_surface_get_device_offset(s, &u, &v);
    if (u || v)
        return false;
    cairo_surface_get_device_scale(s, &u, &v);
    return u == 1 && v == 1 && cairo_xlib_surface_get_visual(s)
           && cairo_xlib_surface_get_screen(s);
}

bool coord251(long n) { return n >= -32768 && n <= 32767; }

// The X server must see a single copy for overlapping moves. Splitting it
// into one copy per clip rectangle can overwrite later source pixels.
GC indexedGC251(CairoCommon& dst, const X11Common& x, bool expose, unsigned long pixel)
{
    std::vector<tools::Rectangle> clips;
    if (!dst.m_aClipRegion.IsEmpty())
        dst.m_aClipRegion.GetRegionRectangles(clips);
    XRectangle boxes[256];
    if (clips.size() > 256)
        return nullptr;
    int count = 0;
    for (const auto& r : clips) {
        if (!coord251(r.Left()) || !coord251(r.Top()) || r.GetWidth() < 1
            || r.GetWidth() > 65535 || r.GetHeight() < 1 || r.GetHeight() > 65535)
            return nullptr;
        boxes[count++] = {short(r.Left()),short(r.Top()),
                          static_cast<unsigned short>(r.GetWidth()),
                          static_cast<unsigned short>(r.GetHeight())};
    }
    XGCValues values{};
    values.foreground = pixel;
    values.graphics_exposures = expose ? True : False;
    Display* display = x.GetXDisplay();
    GC gc = XCreateGC(display, x.GetDrawable(), GCForeground | GCGraphicsExposures, &values);
    if (gc && count)
        XSetClipRectangles(display, gc, 0, 0, boxes, count, Unsorted);
    return gc;
}

bool indexedFill251(CairoCommon& dst, const X11Common& x, const Color& color,
                    long left, long top, long width, long height)
{
    if (color.GetAlpha() != 255 || dst.m_ePaintMode != PaintMode::Over
        || !coord251(left) || !coord251(top) || width <= 0 || width > 32767
        || height <= 0 || height > 32767 || !indexedSurface251(dst, x))
        return false;
    auto* s = dst.m_pSurface;
    auto* screen = cairo_xlib_surface_get_screen(s);
    unsigned long pixel;
    if (cairo_xlib_surface_get_visual(s)->visualid != DefaultVisualOfScreen(screen)->visualid
        || x.GetColormap().GetXColormap() != DefaultColormapOfScreen(screen)
        || !rolePixel251(DefaultColormapOfScreen(screen), color.GetRed(), color.GetGreen(),
                         color.GetBlue(), &pixel))
        return false;
    cairo_surface_flush(s);
    GC gc = indexedGC251(dst, x, false, pixel);
    if (!gc)
        return false;
    XFillRectangle(x.GetXDisplay(), x.GetDrawable(), gc, left, top, width, height);
    XFreeGC(x.GetXDisplay(), gc);
    cairo_surface_mark_dirty_rectangle(s, left, top, width, height);
    return true;
}

bool indexedCopy251(CairoCommon& dst, const X11Common& dx, CairoCommon& src,
                    const X11Common& sx, const SalTwoRect& r, bool scroll)
{
    if (r.mnSrcWidth <= 0 || r.mnSrcWidth > 65535 || r.mnSrcHeight <= 0
        || r.mnSrcHeight > 65535 || r.mnSrcWidth != r.mnDestWidth
        || r.mnSrcHeight != r.mnDestHeight || !coord251(r.mnSrcX) || !coord251(r.mnSrcY)
        || !coord251(r.mnDestX) || !coord251(r.mnDestY)
        || !indexedSurface251(dst, dx) || !indexedSurface251(src, sx))
        return false;
    auto* s = src.m_pSurface;
    auto* d = dst.m_pSurface;
    if (sx.GetXDisplay() != dx.GetXDisplay()
        || sx.GetColormap().GetXColormap() != dx.GetColormap().GetXColormap()
        || cairo_xlib_surface_get_screen(s) != cairo_xlib_surface_get_screen(d)
        || cairo_xlib_surface_get_visual(s) != cairo_xlib_surface_get_visual(d)
        || (sx.GetDrawable() == dx.GetDrawable()) != scroll)
        return false;
    if (!scroll && (r.mnSrcX < 0 || r.mnSrcY < 0
        || r.mnSrcWidth > cairo_xlib_surface_get_width(s) - r.mnSrcX
        || r.mnSrcHeight > cairo_xlib_surface_get_height(s) - r.mnSrcY))
        return false;
    cairo_surface_flush(s);
    if (s != d)
        cairo_surface_flush(d);
    GC gc = indexedGC251(dst, dx, scroll, 0);
    if (!gc)
        return false;
    XCopyArea(dx.GetXDisplay(), sx.GetDrawable(), dx.GetDrawable(), gc, r.mnSrcX,
              r.mnSrcY, r.mnSrcWidth, r.mnSrcHeight, r.mnDestX, r.mnDestY);
    XFreeGC(dx.GetXDisplay(), gc);
    cairo_surface_mark_dirty_rectangle(d, r.mnDestX, r.mnDestY, r.mnDestWidth, r.mnDestHeight);
    return true;
}
}
