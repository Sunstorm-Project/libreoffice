// Keep the existing palette conversion but bound source and target mappings.
static bool stripCopy251(CairoCommon& dst, CairoCommon& src, const SalTwoRect& r)
{
    auto* s=src.m_pSurface;
    auto* d=dst.m_pSurface;
    if (!s || !d || src.m_fScale!=1 || dst.m_fScale!=1 ||
        r.mnSrcWidth<=0 || r.mnSrcHeight<=0 || r.mnSrcWidth!=r.mnDestWidth ||
        r.mnSrcHeight!=r.mnDestHeight || r.mnSrcX<0 || r.mnSrcY<0 ||
        r.mnDestX<0 || r.mnDestY<0) return false;
    for (auto* surface : {s,d}) {
        if (cairo_surface_get_type(surface)!=CAIRO_SURFACE_TYPE_XLIB ||
            cairo_xlib_surface_get_depth(surface)!=8 || cairo_surface_status(surface))
            return false;
        double x,y;
        cairo_surface_get_device_offset(surface,&x,&y);
        if (x!=0 || y!=0) return false;
    }
    // Cairo reads the whole source even for a small exposed strip.
    // Choose the path by source surface size, not the damaged rectangle.
    if (cairo_xlib_surface_get_width(s)<512 || cairo_xlib_surface_get_height(s)<384)
        return false;
    if (cairo_xlib_surface_get_screen(s)!=cairo_xlib_surface_get_screen(d) ||
        cairo_xlib_surface_get_drawable(s)==cairo_xlib_surface_get_drawable(d) ||
        r.mnSrcWidth>cairo_xlib_surface_get_width(s)-r.mnSrcX ||
        r.mnSrcHeight>cairo_xlib_surface_get_height(s)-r.mnSrcY ||
        r.mnDestWidth>cairo_xlib_surface_get_width(d)-r.mnDestX ||
        r.mnDestHeight>cairo_xlib_surface_get_height(d)-r.mnDestY)
        return false;
    std::vector<tools::Rectangle> clips;
    if (!dst.m_aClipRegion.IsEmpty()) dst.m_aClipRegion.GetRegionRectangles(clips);
    auto* display=cairo_xlib_surface_get_display(s);
    auto* visual=cairo_xlib_surface_get_visual(s);
    if (!visual || visual!=cairo_xlib_surface_get_visual(d)) return false;
    cairo_surface_flush(s);
    auto drawable=cairo_xlib_surface_get_drawable(s);
    Pixmap pix=XCreatePixmap(display,drawable,r.mnSrcWidth,std::min<int>(64,r.mnSrcHeight),8);
    XGCValues values{};
    values.graphics_exposures=False;
    GC gc=XCreateGC(display,pix,GCGraphicsExposures,&values);
    if (!gc) { XFreePixmap(display,pix); return false; }
    cairo_t* cr=cairo_create(d);
    if (!clips.empty()) {
        for (auto const& b:clips)
            cairo_rectangle(cr,b.Left(),b.Top(),b.GetWidth(),b.GetHeight());
        cairo_clip(cr);
    }
    cairo_set_operator(cr,CAIRO_OPERATOR_SOURCE);
    for (int y=0; y<r.mnSrcHeight; y+=64) {
        int h=std::min<int>(64,r.mnSrcHeight-y);
        XCopyArea(display,drawable,pix,gc,r.mnSrcX,r.mnSrcY+y,r.mnSrcWidth,h,0,0);
        auto* image=cairo_xlib_surface_create(display,pix,visual,r.mnSrcWidth,h);
        if (cairo_surface_status(image)) {
            cairo_surface_destroy(image);
            cairo_destroy(cr);
            XFreeGC(display,gc);
            XFreePixmap(display,pix);
            return false;
        }
        cairo_save(cr);
        cairo_rectangle(cr,r.mnDestX,r.mnDestY+y,r.mnDestWidth,h);
        cairo_clip(cr);
        cairo_translate(cr,r.mnDestX,r.mnDestY+y);
        cairo_set_source_surface(cr,image,0,0);
        cairo_pattern_set_extend(cairo_get_source(cr),CAIRO_EXTEND_PAD);
        cairo_paint(cr);
        cairo_restore(cr);
        cairo_surface_destroy(image);
    }
    bool success=cairo_status(cr)==CAIRO_STATUS_SUCCESS;
    cairo_destroy(cr);
    XFreeGC(display,gc);
    XFreePixmap(display,pix);
    return success;
}
