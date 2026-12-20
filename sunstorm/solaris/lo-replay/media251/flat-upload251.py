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


if __name__ == '__main__':
    out = Path(sys.argv[1]).resolve(strict=True)
    for unit in ('visual', 'surface'):
        name = 'cairo-xlib-'+unit+'.c'
        path = out/name
        path.write_text(generate(unit, (Path('../src')/name).read_text()))
        obj = 'src/libcairo-lo.so.2.11804.4.p/'+name+'.o'
        line = subprocess.check_output(['ninja','-t','commands',obj], text=True).splitlines()[-1]
        cmd = shlex.split(line)
        if cmd[-2:] != ['-c', '../src/'+name]:
            raise ValueError(line)
        subprocess.run(cmd[:cmd.index('-MD')]+['-c', path, '-o', out/(unit+'.o')], check=True)
