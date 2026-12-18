from pathlib import Path
src=Path('/out/media251/core8-251.py').read_text()
src=src.replace('const cairo_color_t *color)\'', 'const cairo_color_t *color, unsigned char *tile)\'')
src=src.replace("s.index('static const int8_t dither_pattern')","s.index('static int bits_per_pixel')")
src=src.replace('return _pseudocolor_to_rgb888 (v, pixel) == rgb ? (int) pixel : -1;', '''if (_pseudocolor_to_rgb888 (v, pixel) == rgb) return (int) pixel;
    for (int y=0; y<4; y++) {
        for (int x=0; x<4; x++) {
            int dy = (y+(int)dst->base.device_transform.y0)&3;
            int dx = (x+(int)dst->base.device_transform.x0)&3;
            tile[4*y+x] = _pseudocolor_from_rgb888_dither(v,r,g,b,dither_pattern[dy][dx]);
        }
    }
    return 256;''')
src=src.replace('int pixel = 0;', 'int pixel = 0; unsigned char tile[16];').replace('sst251_index (dst, color);','sst251_index (dst, color, tile);')
src=src.replace("compile_one('core-compositor',s)", """s=replace(s,'    if (dst->visual && dst->visual->class != TrueColor && 0) {','''    if (pixel == 256) {
        Pixmap pix = XCreatePixmap (fb->dpy, fb->drawable, 4, 4, 8);
        XImage img;
        memset(&img,0,sizeof(img));
        img.width = img.height = 4;
        img.format = ZPixmap;
        img.depth = img.bits_per_pixel = img.bitmap_unit = img.bitmap_pad = 8;
        img.bytes_per_line = 4;
        img.byte_order = ImageByteOrder(fb->dpy);
        img.bitmap_bit_order = BitmapBitOrder(fb->dpy);
        img.data = (char *)tile;
        if (!XInitImage(&img)) {
            XFreePixmap(fb->dpy,pix);
            _cairo_xlib_surface_put_gc(dst->display,dst,fb->gc);
            return CAIRO_INT_STATUS_UNSUPPORTED;
        }
        XPutImage(fb->dpy,pix,fb->gc,&img,0,0,0,0,4,4);
        XSetTile(fb->dpy,fb->gc,pix);
        XSetTSOrigin(fb->dpy,fb->gc,0,0);
        XSetFillStyle(fb->dpy,fb->gc,FillTiled);
        XFreePixmap(fb->dpy,pix);
    } else if (dst->visual && dst->visual->class != TrueColor && 0) {''')
s=replace(s,'    //cairo_surface_destroy (fb->dither);','    // no client-side tile storage')
s=replace(s,'    _cairo_xlib_surface_put_gc (dst->display, dst, fb->gc);','''    if (dst->visual && dst->visual->class == PseudoColor)
        XSetFillStyle(fb->dpy,fb->gc,FillSolid);
    _cairo_xlib_surface_put_gc (dst->display, dst, fb->gc);''')
compile_one('core-compositor',s)""")
exec(compile(src,'tiles251-generated','exec'))
