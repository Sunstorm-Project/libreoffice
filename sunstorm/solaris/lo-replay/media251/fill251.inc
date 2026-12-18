// Reuse exact pixels on the same server and default colormap. No allocations.
extern "C" int rolePixel251(Colormap,unsigned,unsigned,unsigned,unsigned long*);
static bool fillIndexed251(CairoCommon& a, const X11Common& dest, long x,long y,long w,long h)
{
    auto* s=a.m_pSurface;
    if (!s || !dest.m_pColormap || !a.m_oFillColor || a.m_oFillColor->GetAlpha()!=255 ||
        a.m_oLineColor || a.m_ePaintMode!=PaintMode::Over || a.m_fScale!=1 ||
        x<0 || y<0 || x>32767 || y>32767 || w<1 || h<1 || w>32767 || h>32767 ||
        w*h<8192 || cairo_surface_get_type(s)!=CAIRO_SURFACE_TYPE_XLIB ||
        cairo_surface_status(s) || cairo_xlib_surface_get_depth(s)!=8 ||
        cairo_xlib_surface_get_drawable(s)!=dest.GetDrawable()) return false;
    auto* screen=cairo_xlib_surface_get_screen(s);
    auto* d=cairo_xlib_surface_get_display(s);
    auto* visual=cairo_xlib_surface_get_visual(s);
    if (!screen || d!=dest.GetXDisplay() || !visual || visual->visualid!=DefaultVisualOfScreen(screen)->visualid ||
        dest.GetColormap().GetXColormap()!=DefaultColormapOfScreen(screen)) return false;
    double dx,dy;
    cairo_surface_get_device_offset(s,&dx,&dy);
    if (dx || dy) return false;
    cairo_surface_get_device_scale(s,&dx,&dy);
    if (dx!=1 || dy!=1) return false;
    std::vector<tools::Rectangle> clips;
    if (!a.m_aClipRegion.IsEmpty()) a.m_aClipRegion.GetRegionRectangles(clips);
    if (clips.size()>64) return false;
    XRectangle boxes[64];
    int n=0;
    for (auto const& b:clips) {
        if (b.Left()<0 || b.Top()<0 || b.Left()>32767 || b.Top()>32767 ||
            b.GetWidth()<1 || b.GetHeight()<1 || b.GetWidth()>32767 || b.GetHeight()>32767)
            return false;
        boxes[n++]={short(b.Left()),short(b.Top()),static_cast<unsigned short>(b.GetWidth()),
                    static_cast<unsigned short>(b.GetHeight())};
    }
    XGCValues gcval{};
    Color color=*a.m_oFillColor;
    if (!rolePixel251(DefaultColormapOfScreen(screen),color.GetRed(),color.GetGreen(),
                      color.GetBlue(),&gcval.foreground)) return false;
    cairo_surface_flush(s);
    GC gc=XCreateGC(d,dest.GetDrawable(),GCForeground,&gcval);
    if (!gc) return false;
    if (n) XSetClipRectangles(d,gc,0,0,boxes,n,Unsorted);
    XFillRectangle(d,dest.GetDrawable(),gc,x,y,w,h);
    XFreeGC(d,gc);
    cairo_surface_mark_dirty_rectangle(s,x,y,w,h);
    static unsigned count;
    if (count<8 && getenv("SST251_FILL_TRACE")) {
        ++count;
        fprintf(stderr,"fill251 %ldx%ld pixel=%lu clips=%d\n",w,h,gcval.foreground,n);
    }
    return true;
}
