#!/bin/bash
set -eu
cd /out/media251
source <(head -8 native-ui251.sh)
python3 direct251.py
sparc-sun-solaris2.7-g++ -I/src/framework/inc "${flags[@]}" -UVCL_DLLIMPLEMENTATION -DFWK_DLLIMPLEMENTATION -I/src/framework/source/uielement -c direct251.cxx -o direct251.o
SST251_NATIVE=1 SST251_HIDE=1 SST251_ORDER=1 TEXT_READ251=1 COMMAND_CACHE251=1 DIRECT251=1 python3 merge251.py
sparc-sun-solaris2.7-strip --strip-unneeded -o direct251.so /tmp/desktop251-local/direct/libsofficeapp.so
symbols(){ sparc-sun-solaris2.7-nm -D "$1"|awk '{print $(NF-1),$NF}'|LC_ALL=C sort; }
diff <(symbols command-cache251.so) <(symbols direct251.so)
deps(){ readelf -d "$1"|grep -E 'NEEDED|SONAME|TEXTREL|RPATH|RUNPATH'; }
diff <(deps command-cache251.so) <(deps direct251.so)
