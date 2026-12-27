#!/bin/bash
set -eu
cd /out/media251
export NATIVE_WARNING251=1 INFO_PLUGIN251=1 DIALOG_PLUGIN251=1
source <(head -8 native-gen251.sh)
python3 - <<'PY'
from pathlib import Path as P
import os, runpy
if os.getenv('SST251_INDEXED_DRAW') == '1':
    src=P('/src/vcl/unx/generic/gdi/X11CairoSalGraphicsImpl.cxx')
    P('fill251.cxx').write_text(runpy.run_path('indexed-draw251.py')['transform'](src.read_text()))
else:
    s=P('copy8-251.cxx').read_text()
    k='void X11CairoSalGraphicsImpl::drawRect('
    a='    mrCairoCommon.drawRect('
    assert s.count(k)==s.count(a)==1 and 'SST251_XSCROLL' in s
    P('fill251.cxx').write_text(s.replace(k,'#include "fill251.inc"\n'+k).replace(a,'''    if (getenv("SST251_FILL") && fillIndexed251(mrCairoCommon,mrParent.maX11Common,nX,nY,nWidth,nHeight))
        return;
'''+a))
s=P('dialog-plugin251.list').read_text()
if s.count('/native-saldisp.o') != 1:
    raise ValueError('missing native display object')
s='\n'.join(str(P.cwd()/'native-saldisp.o') if P(obj).name=='native-saldisp.o' else obj
            for obj in s.split())+'\n'
for old,new in [('copy8-251','fill251'),('native-widget','fill-widget251'),('native-panel','fill-panel251')]:
    assert s.count('/'+old+'.o')==1
    s=s.replace('/'+old+'.o','/'+new+'.o')
# Older dialog lists predate the native drop target. Always link the
# freshly compiled target exactly once with the current panel.
drop=str(P.cwd()/'native-drop251.o')
objects=[obj for obj in s.split() if P(obj).name!='native-drop251.o']
P('fill251.list').write_text('\n'.join(objects+[drop])+'\n')
PY
python3 -IB native-gen251.py
for src in fill251 native-panel native-drop251 native-saldisp; do
    target=$src
    if [[ $src == native-panel ]]; then target=fill-panel251; fi
    sparc-sun-solaris2.7-g++ "${flags[@]}" -I/src/vcl/unx/generic/gdi -UVCL_DLLIMPLEMENTATION -DVCLPLUG_GEN_IMPLEMENTATION -c "$src.cxx" -o "$target.o"
done
python3 fill-panel251.py
source <(sed -n '/^cc=/,/^"\$cc"/p' native-gen251.sh|sed 's/native-widget.o/fill-widget251.o/;s/native-panel.c/fill-widget251.c/')
COPY8251=1 SERVICE_ADVICE251=1 FILL251=1 python3 module-advice251.py
tar -xOf fill251.tar libvclplug_genlo.so >fill251.so
grep -aq SST251_FILL fill251.so
