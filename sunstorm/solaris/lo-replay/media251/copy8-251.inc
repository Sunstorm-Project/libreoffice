// Offscreen X11 pixmaps are already indexed. Keep 1:1 copies on the server.
static bool copyIndexed251(CairoCommon& dst, CairoCommon& src, const SalTwoRect& r)
{
    auto* s = src.m_pSurface;
    auto* d = dst.m_pSurface;
    if (!s || !d || src.m_fScale!=1 || dst.m_fScale!=1 ||
        r.mnSrcWidth<512 || r.mnSrcHeight<384 || r.mnSrcWidth!=r.mnDestWidth ||
        r.mnSrcHeight!=r.mnDestHeight || r.mnSrcX<0 || r.mnSrcY<0 ||
        r.mnDestX<0 || r.mnDestY<0 || r.mnDestX>32767 || r.mnDestY>32767)
        return false;
    for (auto* surface : {s,d}) {
        if (cairo_surface_get_type(surface)!=CAIRO_SURFACE_TYPE_XLIB ||
            cairo_xlib_surface_get_depth(surface)!=8 || cairo_surface_status(surface))
            return false;
        double x,y;
        cairo_surface_get_device_offset(surface,&x,&y);
        if (x!=0 || y!=0) return false;
    }
    if (cairo_xlib_surface_get_screen(s)!=cairo_xlib_surface_get_screen(d) ||
        cairo_xlib_surface_get_visual(s)!=cairo_xlib_surface_get_visual(d) ||
        r.mnSrcWidth>cairo_xlib_surface_get_width(s)-r.mnSrcX ||
        r.mnSrcHeight>cairo_xlib_surface_get_height(s)-r.mnSrcY)
        return false;
    std::vector<tools::Rectangle> rects;
    if (!dst.m_aClipRegion.IsEmpty()) dst.m_aClipRegion.GetRegionRectangles(rects);
    if (rects.size()>256) return false;
    XRectangle boxes[256];
    int count=0;
    for (const auto& b:rects) {
        if (b.Left()<0 || b.Top()<0 || b.Left()>32767 || b.Top()>32767 ||
            b.GetWidth()<=0 || b.GetHeight()<=0 || b.GetWidth()>32767 || b.GetHeight()>32767)
            return false;
        boxes[count++]={short(b.Left()),short(b.Top()),static_cast<unsigned short>(b.GetWidth()),static_cast<unsigned short>(b.GetHeight())};
    }
    cairo_surface_flush(s);
    cairo_surface_flush(d);
    Display* display=cairo_xlib_surface_get_display(d);
    auto target=cairo_xlib_surface_get_drawable(d);
    XGCValues values{};
    values.graphics_exposures=False;
    GC gc=XCreateGC(display,target,GCGraphicsExposures,&values);
    if (!gc) return false;
    if (count) XSetClipRectangles(display,gc,0,0,boxes,count,Unsorted);
    XCopyArea(display,cairo_xlib_surface_get_drawable(s),target,gc,
        r.mnSrcX,r.mnSrcY,r.mnSrcWidth,r.mnSrcHeight,r.mnDestX,r.mnDestY);
    XFreeGC(display,gc);
    cairo_surface_mark_dirty_rectangle(d,r.mnDestX,r.mnDestY,r.mnDestWidth,r.mnDestHeight);
    return true;
}
