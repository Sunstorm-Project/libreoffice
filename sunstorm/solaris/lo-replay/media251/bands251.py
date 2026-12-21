"""Compile only the fallback compositor in scratch, using its Ninja flags."""
from pathlib import Path
import subprocess as sp,shlex,re,sys
if len(sys.argv) > 2:
    raise SystemExit('usage: bands251.py [scratch-directory]')
work = Path(sys.argv[1]).resolve(strict=True) if len(sys.argv) == 2 else Path('/tmp')
s=Path('../src/cairo-fallback-compositor.c').read_text()
def band(m):
    op=m[2]
    guard='extents->source_pattern.base.type == CAIRO_PATTERN_TYPE_SOLID'
    if op=='mask':guard+=' && extents->mask_pattern.base.type == CAIRO_PATTERN_TYPE_SOLID'
    return '''    cairo_rectangle_int_t band = extents->is_bounded ? extents->bounded : extents->unbounded;
    int bottom = band.y + band.height;
    int rows = band.height;
    if (band.width > 500 && band.height > 300)
        fprintf(stderr, "region %s %dx%d pattern=%d op=%d\\n", __FUNCTION__, band.width, band.height, extents->source_pattern.base.type, extents->op);
    if (extents->surface->type == CAIRO_SURFACE_TYPE_XLIB &&
        '''+guard+''' && rows > 8 && band.width >= 256) {
        int limit = cairo_xlib_surface_get_depth (extents->surface) == 8
                  ? band_rows251 (band.width) : 64;
        rows = MIN (rows, limit);
    }
    do {
        band.height = MIN(rows, bottom - band.y);
'''+m[1].replace('extents->unbounded','band')+'''
        status = _cairo_surface_unmap_image (extents->surface, image);
        if (status) return status;
        band.y += band.height;
    } while (band.y < bottom);
    return CAIRO_INT_STATUS_SUCCESS;'''
s,n=re.subn(r'(    image = _cairo_surface_map_to_image [^;]+;\s+status = _cairo_surface_offset_(\w+) [^;]+;)\s+return _cairo_surface_unmap_image [^;]+;',band,s)
assert n==5
anchor='static cairo_int_status_t\n_cairo_fallback_compositor_paint ('
assert s.count(anchor)==1
s=s.replace(anchor,Path(__file__).with_name('paint-bands251.inc').read_text()+'\n'+anchor)
anchor='    int rows = band.height;'
assert s.count(anchor)==5
s=s.replace(anchor,anchor+"""
    if (extents->surface->type == CAIRO_SURFACE_TYPE_XLIB &&
        extents->source_pattern.base.type == CAIRO_PATTERN_TYPE_SURFACE) {
        cairo_surface_t *source = NULL;
        const char *mode = getenv ("SST251_PAINT_BANDS");
        if (mode && mode[0]=='1' && !mode[1] && source_bands251 (extents, band, &source)) {
            if (getenv ("SST251_PAINT_TRACE"))
                fprintf (stderr, "paint251 paired %dx%d\\n", band.width, band.height);
            return paint_bands251 (extents, band, source);
        }
        if (getenv ("SST251_PAINT_TRACE") && band.width >= 256)
            fprintf (stderr, "paint251 whole %dx%d type=%d\\n", band.width, band.height,
                     ((const cairo_surface_pattern_t *)&extents->source_pattern.base)->surface->type);
    }
""",1)
src=work/'bands251.c'
src.write_text(s)
obj='src/libcairo-lo.so.2.11804.4.p/cairo-fallback-compositor.c.o'
args=shlex.split(sp.check_output(['ninja','-t','commands',obj],text=True).splitlines()[-1])
sp.run(args[:args.index('-MD')]+['-c',src,'-o',work/'bands251.o'],check=True)
