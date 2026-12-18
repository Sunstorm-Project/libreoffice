#!/bin/bash
set -eu
cd /out/media251
source <(head -8 native-ui251.sh)
python3 info251.py
sparc-sun-solaris2.7-g++ -I$t/libxml2/include -I/src/sw/source/core/inc -I/src/sw/source/filter/inc -I/src/sw/source/uibase/inc -I/src/sw/inc -I$w/SdiTarget/sw/sdi "${flags[@]}" -UVCL_DLLIMPLEMENTATION -DSW_DLLIMPLEMENTATION -c info251.cxx -o info251.o
INFO_WRITER251=1 python3 module-advice251.py
INFO_PLUGIN251=1 bash warning251.sh
