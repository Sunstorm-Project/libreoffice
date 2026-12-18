#!/bin/bash
set -eu
cd /out/media251
source <(head -8 native-ui251.sh)
python3 pages251.py
python3 drawtrace251.py
for n in sdwindow viewshe2; do
sparc-sun-solaris2.7-g++ -I/src/sd/source/ui/view -I/src/sd/inc "${flags[@]}" -UVCL_DLLIMPLEMENTATION -DSD_DLLIMPLEMENTATION -I/src/sd/inc -I/src/sd/source/ui/inc -I/src/sd/source/ui/slidesorter/inc -I/src/sd/source/ui/slidesorter/view -I$w/SdiTarget/sd/sdi -c "${n}251.cxx" -o "${n}251.o"
done
PAGES251=1 python3 module-advice251.py
