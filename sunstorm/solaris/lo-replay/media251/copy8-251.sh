#!/bin/bash
set -eu
cd /out/media251
source <(head -8 native-ui251.sh)
python3 - <<'PY'
from pathlib import Path
p=Path('/src/vcl/unx/generic/gdi/X11CairoSalGraphicsImpl.cxx')
s=p.read_text()
key='void X11CairoSalGraphicsImpl::copyBits('
old='        source = pSrc->mrCairoCommon.m_pSurface;'
assert s.count(key)==s.count(old)==1
import os
helper=Path('stripcopy251.inc' if os.getenv('STRIPCOPY251')=='1' else 'copy8-251.inc')
s=s.replace(key,helper.read_text().replace('stripCopy251','copyIndexed251')+key).replace(old,'''        if (pSrc->mrParent.m_pVDev && copyIndexed251(mrCairoCommon,pSrc->mrCairoCommon,rTR))
            return;
'''+old)
if os.getenv('SCROLL251')=='1':
    code=Path('copy8-251.inc').read_text().replace('copyIndexed251','scroll251').replace('r.mnSrcWidth<512 || r.mnSrcHeight<384','r.mnSrcWidth<=0 || r.mnSrcHeight<=0').replace('values.graphics_exposures=False','values.graphics_exposures=True')
    code=code.replace('    XFreeGC(display,gc);', r'''    fprintf(stderr,"scroll %ld %ldx%ld %ld,%ld to %ld,%ld clips=%d\n",long(time(nullptr)),long(r.mnSrcWidth),long(r.mnSrcHeight),long(r.mnSrcX),long(r.mnSrcY),long(r.mnDestX),long(r.mnDestY),count);
    XFreeGC(display,gc);''')
    # A scroll shifts the full viewport. X clips the destination and emits
    # GraphicsExpose for missing source pixels. Permit signed X coordinates.
    code=code.replace('r.mnSrcX<0 || r.mnSrcY<0 ||','r.mnSrcX < -32768 || r.mnSrcY < -32768 || r.mnSrcX>32767 || r.mnSrcY>32767 ||').replace('r.mnDestX<0 || r.mnDestY<0','r.mnDestX < -32768 || r.mnDestY < -32768')
    code=code.replace('cairo_xlib_surface_get_width(s)-r.mnSrcX','65535').replace('cairo_xlib_surface_get_height(s)-r.mnSrcY','65535')
    marker='void X11CairoSalGraphicsImpl::copyArea('
    assert s.count(marker)==1
    s=s.replace(marker,code+marker)
    for rect in ['aTR','rTR']:
        marker='    mrCairoCommon.copyBitsCairo('+rect+', source, getAntiAlias());'
        assert s.count(marker)==1
        s=s.replace(marker,'    if (source==mrCairoCommon.m_pSurface && getenv("SST251_XSCROLL") && scroll251(mrCairoCommon,mrCairoCommon,'+rect+')) return;\n'+marker)
Path('copy8-251.cxx').write_text(s)
s=Path('native-gen.list').read_text()
old='/tmp/check/workdir/CxxObject/vcl/unx/generic/gdi/X11CairoSalGraphicsImpl.o'
assert s.count(old)==1
Path('copy8-251.list').write_text(s.replace(old,'/out/media251/copy8-251.o'))
PY
sparc-sun-solaris2.7-g++ "${flags[@]}" -I/src/vcl/unx/generic/gdi -UVCL_DLLIMPLEMENTATION -DVCLPLUG_GEN_IMPLEMENTATION -c copy8-251.cxx -o copy8-251.o
COPY8251=1 SERVICE_ADVICE251=1 python3 module-advice251.py
