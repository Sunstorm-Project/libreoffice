"""Private Cairo experiment. Route eligible indexed fills and blits to Xlib."""
from pathlib import Path
import shlex, subprocess as sp
def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def compile_one(stem,s):
    obj='src/libcairo-lo.so.2.11804.4.p/cairo-xlib-'+stem+'.c.o'
    cmd=shlex.split(sp.check_output(['ninja','-t','commands',obj],text=True).splitlines()[-1])
    p=Path('/tmp/core8-'+stem+'.c')
    p.write_text(s)
    sp.run(cmd[:cmd.index('-MD')]+['-c',p,'-o',p.with_suffix('.o')],check=True)
decl='cairo_private int sst251_index (cairo_xlib_surface_t *dst, const cairo_color_t *color)'
s=Path('/tmp/exact251/surface.c').read_text()
s=replace(s,'surface->compositor = _cairo_xlib_fallback_compositor_get ();','''surface->compositor = surface->depth == 8 ? _cairo_xlib_core_compositor_get () :
            _cairo_xlib_fallback_compositor_get ();'''.replace('surface->depth == 8','depth == 8'))
idx=s.index('static const int8_t dither_pattern')
s=s[:idx]+decl+';\n'+decl+'''
{
    cairo_xlib_visual_info_t *v;
    uint32_t pixel, rgb;
    int r = color->red_short >> 8, g = color->green_short >> 8, b = color->blue_short >> 8;
    if (color->alpha_short != 65535 ||
        _cairo_xlib_screen_get_visual_info (dst->display, dst->screen, dst->visual, &v))
        return -1;
    rgb = (r << 16) | (g << 8) | b;
    pixel = _pseudocolor_from_rgb888_dither (v, r, g, b, 0);
    return _pseudocolor_to_rgb888 (v, pixel) == rgb ? (int) pixel : -1;
}
''' +s[idx:]
compile_one('surface',s)
s=Path('../src/cairo-xlib-core-compositor.c').read_text()
s=replace(s,'/* the low-level interface */',decl+';')
s=replace(s,'    status = _cairo_xlib_surface_get_gc (dst->display, dst, &fb->gc);','''    int pixel = 0;
    if (dst->visual && dst->visual->class == PseudoColor) {
        pixel = sst251_index (dst, color);
        if (pixel < 0) return CAIRO_INT_STATUS_UNSUPPORTED;
    }
    status = _cairo_xlib_surface_get_gc (dst->display, dst, &fb->gc);''')
s=replace(s,'gcv.foreground = color_to_pixel (dst, color);','''gcv.foreground = dst->visual && dst->visual->class == PseudoColor ?
            (unsigned long)pixel : color_to_pixel (dst, color);''')
s=replace(s,'    if (src->depth != dst->depth)','''    if (dst->visual && dst->visual->class == PseudoColor &&
        (src->visual != dst->visual || src->drawable == dst->drawable || src->shm))
        return CAIRO_INT_STATUS_UNSUPPORTED;
    if (src->depth != dst->depth)''')
s=replace(s,'    if (op == CAIRO_OPERATOR_CLEAR)','''    if (dst->visual && dst->visual->class == PseudoColor &&
        (dst->shm || op == CAIRO_OPERATOR_CLEAR))
        return CAIRO_INT_STATUS_UNSUPPORTED;
    if (op == CAIRO_OPERATOR_CLEAR)''')
s=replace(s,'status = upload_image_inplace (dst, src, boxes);','''if (dst->visual && dst->visual->class == PseudoColor) {
            status = copy_boxes (dst, src, boxes);
            release (dst);
            return status;
        }
        status = upload_image_inplace (dst, src, boxes);''')
compile_one('core-compositor',s)
