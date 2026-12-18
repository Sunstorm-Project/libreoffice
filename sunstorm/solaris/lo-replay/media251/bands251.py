"""Compile only the fallback compositor in scratch, using its Ninja flags."""
from pathlib import Path
import subprocess as sp,shlex,re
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
        '''+guard+''' && rows > 64 && band.width >= 256)
        rows = 64;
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
src=Path('/tmp/bands251.c')
src.write_text(s)
obj='src/libcairo-lo.so.2.11804.4.p/cairo-fallback-compositor.c.o'
args=shlex.split(sp.check_output(['ninja','-t','commands',obj],text=True).splitlines()[-1])
sp.run(args[:args.index('-MD')]+['-c',src,'-o','/tmp/bands251.o'],check=True)
