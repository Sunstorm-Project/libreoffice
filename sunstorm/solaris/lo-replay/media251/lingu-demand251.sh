#!/bin/bash
set -eu
cd /out/media251
source <(head -8 native-ui251.sh)
python3 lingu-demand251.py
for unit in lngsvcmgr spelldsp hyphdsp; do
 sparc-sun-solaris2.7-g++ "${flags[@]}" -UVCL_DLLIMPLEMENTATION -DLNG_DLLIMPLEMENTATION -I/src/linguistic/inc -I/src/linguistic/source -c "lingu-demand/$unit.cxx" -o "lingu-demand/$unit.o"
done
LINGU_DEMAND251=1 SST251_NATIVE=1 SST251_HIDE=1 SST251_ORDER=1 TEXT_READ251=1 COMMAND_CACHE251=1 python3 merge251.py
sparc-sun-solaris2.7-strip --strip-unneeded -o lingu-demand251.so /tmp/desktop251-local/lingu-demand/libsofficeapp.so
symbols(){ sparc-sun-solaris2.7-nm -D "$1"|awk '{print $(NF-1),$NF}'|LC_ALL=C sort; }
diff <(symbols command-cache251.so) <(symbols lingu-demand251.so)
deps(){ readelf -d "$1"|grep -E 'NEEDED|SONAME|TEXTREL|RPATH|RUNPATH'; }
diff <(deps command-cache251.so) <(deps lingu-demand251.so)
