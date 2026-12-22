#!/bin/bash
set -eu
cd /out/media251
source ./ui-flags251.sh
python3 - <<'PY'
from pathlib import Path
s=Path('/src/vcl/source/outdev/wallpaper.cxx').read_text()
anchor='    else if( rWallpaper.IsGradient() )'
assert s.count(anchor)==1
s=s.replace('#include <cassert>', '#include <cassert>\n#include <cstdlib>\n#include <vcl/settings.hxx>')
s=s.replace(anchor,'''    else if (rWallpaper.GetStyle() == WallpaperStyle::ApplicationGradient
             && std::getenv("SST251_MOTIF"))
    {
        // Resolve on each paint so CDE palette changes take effect.
        const Wallpaper face(GetSettings().GetStyleSettings().GetFaceColor());
        DrawColorWallpaper(nX, nY, nWidth, nHeight, face);
    }
'''+anchor)
Path('face251.cxx').write_text(s)
PY
ui_flags_for face
sparc-sun-solaris2.7-g++ "${ui_flags[@]}" -c face251.cxx -o face251.o
FACE251=1 MONTH251=1 bash -c "$(sed -n '/^MOTIF_BUILDER251=/p' motif-builder251.sh)"
sparc-sun-solaris2.7-strip --strip-unneeded -o face251.so /tmp/desktop251-local/face251/libsofficeapp.so
source <(sed -n '/^symbols()/,$p' motif-builder251.sh|sed 's/motif-builder251.so/face251.so/g;s/dialog251.so/month251.so/g')
