#!/bin/bash
set -euo pipefail
cd /out/media251
python3 locality251.py
SST251_NATIVE=1 SST251_HIDE=1 SST251_ORDER=1 TEXT_READ251=1 LOCALITY251=1 python3 merge251.py
sparc-sun-solaris2.7-strip --strip-unneeded -o locality251.so /tmp/desktop251-local/locality/libsofficeapp.so
symbols(){ sparc-sun-solaris2.7-nm -D "$1"|awk '{print $(NF-1),$NF}'|LC_ALL=C sort; }
diff <(symbols text-read251.so) <(symbols locality251.so)
deps(){ readelf -d "$1"|grep -E 'NEEDED|SONAME|TEXTREL|RPATH|RUNPATH'; }
diff <(deps text-read251.so) <(deps locality251.so)
