from pathlib import Path
import sys

src = Path(sys.argv[1])

base=src / 'vcl/unx/generic/gdi'
def change(file,old,new):
 p=base/file
 s=p.read_text()
 if new in s:return
 assert s.count(old)==1,(file,old)
 p.write_text(s.replace(old,new))
def prepend(file,a,b):
 change(file,a,'#ifdef SST_SOLARIS7\n'+b+'\n#endif\n'+a)
vd='salvd.cxx'
prepend(vd,'    hDrawable_ = limitXCreatePixmap( GetXDisplay(),\n                                     pDisplay_', '''    if (pDisplay_->GetVisual(m_nXScreen).GetDepth() == 8)
    {
        if (eFormat == DeviceFormat::WITH_ALPHA)
        {
            hDrawable_ = None;
            bExternPixmap_ = false;
            m_bOwnsSurface = true;
            m_pSurface = cairo_image_surface_create(CAIRO_FORMAT_ARGB32, nDX_, nDY_);
            pGraphics_->SetLayout(SalLayoutFlags::NONE);
            pGraphics_->Init(this, nullptr, false);
            return;
        }
        nDepth_ = 8;
    }''')
prepend(vd,'    assert(rData.hDrawable != None);','''    if (rData.pSurface && cairo_surface_get_type(static_cast<cairo_surface_t*>(rData.pSurface)) == CAIRO_SURFACE_TYPE_IMAGE)
    {
        hDrawable_ = None;
        bExternPixmap_ = true;
        m_bOwnsSurface = false;
        m_pSurface = static_cast<cairo_surface_t*>(rData.pSurface);
        m_nXScreen = static_cast<const X11SalGraphics&>(rGraphics).GetScreenNumber();
        nDX_ = nDX = cairo_image_surface_get_width(m_pSurface);
        nDY_ = nDY = cairo_image_surface_get_height(m_pSurface);
        nDepth_ = 32;
        pGraphics_->SetLayout(SalLayoutFlags::NONE);
        pGraphics_->Init(this, nullptr, false);
        return;
    }''')
prepend(vd,'    if (m_bOwnsSurface)\n        cairo_surface_destroy(m_pSurface);\n\n    Pixmap h =', '''    if (m_bOwnsSurface && cairo_surface_get_type(m_pSurface) == CAIRO_SURFACE_TYPE_IMAGE)
    {
        auto* surface = cairo_image_surface_create(CAIRO_FORMAT_ARGB32, nDX, nDY);
        if (cairo_surface_status(surface) != CAIRO_STATUS_SUCCESS)
        {
            cairo_surface_destroy(surface);
            return false;
        }
        cairo_surface_destroy(m_pSurface);
        m_pSurface = surface;
        nDX_ = nDX;
        nDY_ = nDY;
        pGraphics_->Init(this, nullptr, false, bAlphaMaskTransparent);
        return true;
    }''')
for file in ['salgdi.cxx','cairo_xlib_cairo.cxx']:
 for axis in ['width','height']:
  old='cairo_xlib_surface_get_'+axis+'(pSurface)'
  change(file,old,'(cairo_surface_get_type(pSurface) == CAIRO_SURFACE_TYPE_IMAGE ? cairo_image_surface_get_'+axis+'(pSurface) : '+old+')')
prepend('cairo_xlib_cairo.cxx','            Pixmap hPixmap = limitXCreatePixmap( maSysData.pDisplay, maSysData.hDrawable,','''            if (!pFormat || DefaultDepth(maSysData.pDisplay,maSysData.nScreen) == 8)
                return SurfaceSharedPtr(new X11Surface(CairoSurfaceSharedPtr(
                    cairo_image_surface_create(cairo_content_type == CAIRO_CONTENT_ALPHA ? CAIRO_FORMAT_A8 :
                        (cairo_content_type == CAIRO_CONTENT_COLOR ? CAIRO_FORMAT_RGB24 : CAIRO_FORMAT_ARGB32),
                        width, height), &cairo_surface_destroy)));''')
p=base/vd
p.write_text(p.read_text().replace('pGraphics_->Init(this, nullptr, false','pGraphics_->Init(this, nullptr, false'))
change(vd,'    else if( nDeviceDepth == nVisualDepth )','    else if( nDeviceDepth == nVisualDepth || cairo_surface_get_type(pDevice->GetSurface()) == CAIRO_SURFACE_TYPE_IMAGE )')
