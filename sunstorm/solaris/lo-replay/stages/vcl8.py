import sys
from pathlib import Path
p=Path(sys.argv[1])
s=p.read_text()
for anchor,addition in [
('#include <cairo-ft.h>',"""
#if defined(SST_SOLARIS7) && CAIRO_HAS_XLIB_SURFACE
#include <cairo-xlib.h>
#endif"""),
('if (cairo_surface_get_type(target) == CAIRO_SURFACE_TYPE_XLIB)\n        {',"""
#if defined(SST_SOLARIS7) && CAIRO_HAS_XLIB_SURFACE
            // On depth-8 Xsun the XRender workaround can read back the entire drawable.
            if (cairo_xlib_surface_get_depth(target) == 8)
                return cr;
#endif""")]:
 assert s.count(anchor)==1
 s=s.replace(anchor,anchor+addition)
p.write_text(s)
