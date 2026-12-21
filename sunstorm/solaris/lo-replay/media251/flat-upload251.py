"""Build the paired Xlib allocator and upload path in a private Cairo replay."""
from pathlib import Path
import shlex
import subprocess
import sys

here = Path(__file__).resolve().parent


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError('Review Cairo anchor '+old)
    return source.replace(old, new)


def generate(unit, source):
    helper = (here/'flat-index251.inc').read_text()
    if unit == 'visual':
        anchor = 'cairo_status_t\n_cairo_xlib_visual_info_create'
        source = replace(source, anchor, helper+'\n'+anchor)
        source = replace(source, '_cairo_calloc (sizeof (cairo_xlib_visual_info_t))',
                         '_cairo_calloc (sizeof (flat_visual251))')
        return replace(source, '*out = info;', 'flat_build251 (info);\n    *out = info;')
    anchor = 'static const int8_t dither_pattern'
    source = replace(source, anchor, helper+'\n'+anchor)
    anchor = 'x0 = dst_x + surface->base.device_transform.x0;'
    source = replace(source, anchor, 'uint32_t last_rgb = 0xffffffffu, flat = 0;\n        '+anchor)
    return replace(source,
        'out_pixel = _pseudocolor_from_rgb888_dither (visual_info, r, g, b, dither_adjustment);',
        '''uint32_t rgb = (r << 16) | (g << 8) | b;
                    if (last_rgb != rgb) {
                        int index251 = flat_exact251 (visual_info, r, g, b);
                        flat = index251 >= 0 ? (uint32_t) index251 :
                            _pseudocolor_from_rgb888_dither (visual_info, r, g, b, 0);
                        last_rgb = rgb;
                    }
                    out_pixel = flat;''')


def packed_read(source):
    anchor = 'static const int8_t dither_pattern'
    source = replace(source, anchor, (here/'flat-read251.inc').read_text()+'\n'+anchor)
    start = source.index('\n_get_image_surface (')
    stop = source.index('cairo_surface_mark_dirty (&image->base);', start)
    body = source[start:stop]
    anchor = 'x0 = extents->x + surface->base.device_transform.x0;'
    body = replace(body, anchor, '''if (!flat_read251 (ximage, visual_info, row, rowstride)) {
        '''+anchor)
    return source[:start] + body + '}\n        ' + source[stop:]


def bounded_upload(source):
    start = source.index('\n_cairo_xlib_surface_draw_image (')
    stop = source.index('\nstatic cairo_surface_t *', start)
    body = source[start:stop]
    anchor = 'ximage.bits_per_pixel = bits_per_pixel(surface);'
    body = replace(body, anchor, anchor + '''
        cairo_bool_t packed251 =
            surface->depth == 8 && ximage.bits_per_pixel == 8 &&
            surface->visual && surface->visual->class == PseudoColor &&
            (image->format == CAIRO_FORMAT_RGB24 || image->format == CAIRO_FORMAT_ARGB32) &&
            src_x >= 0 && src_y >= 0 && width > 0 && height > 0 &&
            width <= image->width - src_x && height <= image->height - src_y;
        if (packed251) {
            ximage.width = width;
            ximage.height = height;
        }''')
    anchor = 'rowstride = image->stride >> 2;'
    body = replace(body, anchor, '''if (packed251) {
            flat_rect251 (visual_info, image->data, image->stride, src_x, src_y,
                          width, height, (unsigned char *) ximage.data, stride);
            src_x = src_y = 0;
        } else {
        ''' + anchor)
    anchor = 'row += rowstride;'
    body = replace(body, anchor, anchor + '\n        }')
    body = replace(body, 'return CAIRO_STATUS_SUCCESS;', 'return status;')
    return source[:start] + body + source[stop:]


if __name__ == '__main__':
    out = Path(sys.argv[1]).resolve(strict=True)
    for unit in ('visual', 'surface'):
        name = 'cairo-xlib-'+unit+'.c'
        path = out/name
        text = generate(unit, (Path('../src')/name).read_text())
        if unit == 'surface':
            text = bounded_upload(packed_read(text))
            anchor = '\ncairo_status_t\n_cairo_xlib_surface_draw_image ('
            text = replace(text, anchor, '\n'+(here/'flat-rect251.inc').read_text()+anchor)
        path.write_text(text)
        obj = 'src/libcairo-lo.so.2.11804.4.p/'+name+'.o'
        line = subprocess.check_output(['ninja','-t','commands',obj], text=True).splitlines()[-1]
        cmd = shlex.split(line)
        if cmd[-2:] != ['-c', '../src/'+name]:
            raise ValueError(line)
        subprocess.run(cmd[:cmd.index('-MD')]+['-c', path, '-o', out/(unit+'.o')], check=True)
