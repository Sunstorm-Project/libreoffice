#!/bin/bash
set -eu
cd /out/media251
source <(head -8 native-ui251.sh)
python3 - <<'PY'
from pathlib import Path
s=Path('/src/sc/source/ui/view/hdrcont.cxx').read_text()
old='''        if (bDark)
            aFaceColor.IncreaseLuminance(20);
        else
            aFaceColor.DecreaseLuminance(20);'''
assert s.count(old)==1
s=s.replace(old,'''        // Keep the exact CDE face pixel for regular indexed headers.
        // Preserve sheet-view tint, high contrast and selection handling.
        if (bHighContrast || aFaceColor != rStyleSettings.GetFaceColor()
            || !std::getenv("SST251_MOTIF") || !std::getenv("SST251_FILL")
            || !std::getenv("SST251_HEADER"))
        {
            if (bDark)
                aFaceColor.IncreaseLuminance(20);
            else
                aFaceColor.DecreaseLuminance(20);
        }''')
Path('header251.cxx').write_text('#include <cstdlib>\n'+s)
s=Path('formula-demand251.list').read_text()
old='/tmp/check/workdir/CxxObject/sc/source/ui/view/hdrcont.o'
assert s.count(old)==1
Path('header251.list').write_text(s.replace(old,'/out/media251/header251.o'))
PY
sparc-sun-solaris2.7-g++ -I$t/mdds/include -I/src/sc/source/core/inc -I/src/sc/source/filter/inc -I/src/sc/source/ui/inc -I/src/sc/inc -I$w/SdiTarget/sc/sdi -I$w/UnoApiHeadersTarget/oovbaapi/normal -I/src/sc/source/ui/view "${flags[@]}" -UVCL_DLLIMPLEMENTATION -DSC_DLLIMPLEMENTATION -c header251.cxx -o header251.o
FORMULA_DEMAND251=1 HEADER251=1 python3 module-advice251.py
