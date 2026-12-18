#!/bin/bash
set -eu
cd /out/media251
source <(head -8 native-ui251.sh)
python3 formula-demand251.py
for unit in global inputhdl; do
    sparc-sun-solaris2.7-g++ -I/src/sc/source/core/inc -I/src/sc/source/filter/inc -I/src/sc/source/ui/inc -I/src/sc/inc -I$w/SdiTarget/sc/sdi -I$w/UnoApiHeadersTarget/oovbaapi/normal -I/src/sc/source/core/data -I/src/sc/source/ui/app "${flags[@]}" -UVCL_DLLIMPLEMENTATION -DSC_DLLIMPLEMENTATION -c formula-${unit}251.cxx -o formula-${unit}251.o
done
FORMULA_DEMAND251=1 python3 module-advice251.py
