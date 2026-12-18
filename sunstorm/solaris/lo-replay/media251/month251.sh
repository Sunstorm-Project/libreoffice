#!/bin/bash
set -eu
cd /out/media251
source <(head -8 native-ui251.sh)
python3 month251.py
sparc-sun-solaris2.7-g++ "${flags[@]}" -UVCL_DLLIMPLEMENTATION -DSVL_DLLIMPLEMENTATION -I/src/svl/inc -I/src/svl/source/numbers -I$t/fast_float/include -c month251.cxx -o month251.o
MONTH251=1 bash -c "$(sed -n '/^MOTIF_BUILDER251=/p' motif-builder251.sh)"
sparc-sun-solaris2.7-strip --strip-unneeded -o month251.so /tmp/desktop251-local/month251/libsofficeapp.so
source <(sed -n '/^symbols()/,$p' motif-builder251.sh|sed 's/motif-builder251.so/month251.so/g;s/dialog251.so/motif-builder251.so/g')
