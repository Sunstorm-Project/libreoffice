#!/bin/bash
set -eu
cd /out/media251
source <(head -8 native-ui251.sh)
python3 - <<'PY'
from pathlib import Path
p=Path('/src/vcl/unx/generic/gdi/cairotextrender.cxx')
s=p.read_text()
key='if (cairo_surface_get_type(target) == CAIRO_SURFACE_TYPE_XLIB)'
assert s.count(key)==1
s=s.replace(key,'''// Avoid a full target download for a throwaway XRender synchronization read.
        if (cairo_surface_get_type(target) == CAIRO_SURFACE_TYPE_XLIB
            && cairo_xlib_surface_get_depth(target) != 8)''')
s=s.replace('#include <sal/config.h>','#include <sal/config.h>\n#include <cairo-xlib.h>')
Path('text-read251.cxx').write_text(s)
s=Path('libvcllo.native').read_text()
old='/tmp/check/workdir/CxxObject/vcl/unx/generic/gdi/cairotextrender.o'
assert s.count(old)==1
Path('text-read251.list').write_text(s.replace(old,'/out/media251/text-read251.o'))
PY
python3 glyph-run251.py text-read251.cxx
sparc-sun-solaris2.7-g++ "${flags[@]}" -I/src/vcl/unx/generic/gdi  -c text-read251.cxx -o text-read251.o
SST251_NATIVE=1 SST251_HIDE=1 SST251_ORDER=1 TEXT_READ251=1 python3 merge251.py
sparc-sun-solaris2.7-strip --strip-unneeded -o text-read251.so /tmp/desktop251-local/text-read/libsofficeapp.so
