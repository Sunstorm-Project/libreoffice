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
if [[ ${STOCK_TEST251:-0} == 1 ]]; then
    sed '/if(!Application::IsHeadlessModeEnabled() /i #include "stock-test251.inc"' motif-builder251.cxx >stock251.cxx
    test "$(grep -c stock-test251 stock251.cxx)" = 1
else
    cp motif-builder251.cxx stock251.cxx
fi
ui_flags_for motif-builder
sparc-sun-solaris2.7-g++ "${ui_flags[@]}" -c stock251.cxx -o stock251.o
STOCK251=1 FACE251=1 MONTH251=1 bash -c "$(sed -n '/^MOTIF_BUILDER251=/p' motif-builder251.sh)"
sparc-sun-solaris2.7-strip --strip-unneeded -o stock251.so /tmp/desktop251-local/stock251/libsofficeapp.so
symbols(){ sparc-sun-solaris2.7-nm -D "$1"|awk '{print $(NF-1),$NF}'|LC_ALL=C sort; }
diff <(symbols face251.so) <(symbols stock251.so)
deps(){ readelf -d "$1"|grep -E 'NEEDED|SONAME|TEXTREL|RPATH|RUNPATH'; }
diff <(deps face251.so) <(deps stock251.so)
