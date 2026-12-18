#!/bin/bash
set -eu
cd /out/media251
source <(head -8 native-ui251.sh)
python3 preview-demand251.py
for n in SlsRequestFactory SlsQueueProcessor SlsBitmapCache SlideSorterView; do
  sparc-sun-solaris2.7-g++ "${flags[@]}" -UVCL_DLLIMPLEMENTATION -DSD_DLLIMPLEMENTATION -I/src/sd/inc -I/src/sd/source/ui/slidesorter/view -I/src/sd/source/ui/inc -I/src/sd/source/ui/slidesorter/inc -I/src/sd/source/ui/slidesorter/cache -I$w/SdiTarget/sd/sdi -c "${n}251.cxx" -o "${n}251.o"
done
PAGES251=1 PREVIEW_DEMAND251=1 python3 module-advice251.py
