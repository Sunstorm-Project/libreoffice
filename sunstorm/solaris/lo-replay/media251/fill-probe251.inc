// Keep a bounded set of exact read-only pixels on this X connection.
// XCloseDisplay releases them. Never approximate a document colour.
static bool fillPixel251(Display* d, Colormap cm, Color c, unsigned long& pixel)
{
    struct Entry { Display* d; Colormap cm; Color c; unsigned long p; };
    static Entry entries[8];
    static unsigned used;
    for (unsigned i=0; i<used; ++i) {
        const auto& e=entries[i];
        if (d==e.d && cm==e.cm && c==e.c) { pixel=e.p; return true; }
    }
    if (used==8) return false;
    XColor x{};
    x.red=c.GetRed()*257; x.green=c.GetGreen()*257; x.blue=c.GetBlue()*257;
    if (!XAllocColor(d,cm,&x)) return false;
    if ((x.red>>8)!=c.GetRed() || (x.green>>8)!=c.GetGreen() || (x.blue>>8)!=c.GetBlue()) {
        XFreeColors(d,cm,&x.pixel,1,0);
        return false;
    }
    pixel=x.pixel;
    entries[used++]={d,cm,c,pixel};
    return true;
}

static bool fillIndexed251(CairoCommon& a, const X11Common& dest, long x,long y,long w,long h)
{
    auto* s=a.m_pSurface;
    static unsigned traceCount;
    const bool trace=w>=128 && h>=12 && w<=32767 && h<=32767 && w*h>=8192 &&
        traceCount<30 && getenv("SST251_FILL_TRACE");
    if (trace) {
        ++traceCount;
        fprintf(stderr,"rect251 %ld,%ld %ldx%ld fill=%d line=%d cm=%d type=%d\n",
            x,y,w,h,int(bool(a.m_oFillColor)),int(bool(a.m_oLineColor)),int(bool(dest.m_pColormap)),
            s?int(cairo_surface_get_type(s)):-1);
    }
    if (!s || !dest.m_pColormap || !a.m_oFillColor || a.m_oFillColor->GetAlpha()!=255 ||
        a.m_oLineColor || a.m_ePaintMode!=PaintMode::Over || a.m_fScale!=1 ||
        x<0 || y<0 || x>32767 || y>32767 || w<1 || h<1 || w>32767 || h>32767 ||
        w*h<8192 || cairo_surface_get_type(s)!=CAIRO_SURFACE_TYPE_XLIB ||
        cairo_surface_status(s) || cairo_xlib_surface_get_depth(s)!=8 ||
        cairo_xlib_surface_get_drawable(s)!=dest.GetDrawable()) return false;
    auto* screen=cairo_xlib_surface_get_screen(s);
    auto* d=cairo_xlib_surface_get_display(s);
    auto* visual=cairo_xlib_surface_get_visual(s);
    if (trace && screen) fprintf(stderr,"visual251 same=%d id=%d cmap=%d color=%02x%02x%02x\n",
        int(visual==DefaultVisualOfScreen(screen)),int(visual && visual->visualid==DefaultVisualOfScreen(screen)->visualid),
        int(dest.GetColormap().GetXColormap()==DefaultColormapOfScreen(screen)),
        a.m_oFillColor->GetRed(),a.m_oFillColor->GetGreen(),a.m_oFillColor->GetBlue());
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
    if (!fillPixel251(d,DefaultColormapOfScreen(screen),*a.m_oFillColor,gcval.foreground)) {
        if (trace) fprintf(stderr,"pixel251 unavailable\n");
        return false;
    }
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
