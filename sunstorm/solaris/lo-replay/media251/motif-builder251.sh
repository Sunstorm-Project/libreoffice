#!/bin/bash
set -eu
cd /out/media251
source ./ui-flags251.sh
python3 weld-forward251.py
python3 owned251.py
python3 weld-inventory251.py
python3 motif-builder251.py
python3 strict-dialog251.py
python3 check-native251.py
ui_flags_for strict-dialog
sparc-sun-solaris2.7-g++ "${ui_flags[@]}" -c strict-dialog251.cxx -o strict-dialog251.o
ui_flags_for motif-builder
sparc-sun-solaris2.7-g++ "${ui_flags[@]}" -c motif-builder251.cxx -o motif-builder251.o
MOTIF_BUILDER251=1 DIALOG251=1 LINGU_DEMAND251=1 SST251_NATIVE=1 SST251_HIDE=1 SST251_ORDER=1 TEXT_READ251=1 COMMAND_CACHE251=1 python3 merge251.py
sparc-sun-solaris2.7-strip --strip-unneeded -o motif-builder251.so /tmp/desktop251-local/motif-builder251/libsofficeapp.so
symbols(){ sparc-sun-solaris2.7-nm -D "$1"|awk '{print $(NF-1),$NF}'|LC_ALL=C sort; }
diff <(symbols dialog251.so) <(symbols motif-builder251.so)
deps(){ readelf -d "$1"|grep -E 'NEEDED|SONAME|TEXTREL|RPATH|RUNPATH'; }
diff <(deps dialog251.so) <(deps motif-builder251.so)
