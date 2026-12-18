#!/bin/bash
set -eu
cd /out/media251
SST251_NATIVE=1 SST251_HIDE=1 SST251_ORDER=1 TEXT_READ251=1 COMMAND_CACHE251=1 GC251=1 python3 merge251.py
sparc-sun-solaris2.7-strip --strip-unneeded -o gc251.so /tmp/desktop251-local/gc251/libsofficeapp.so
symbols(){ sparc-sun-solaris2.7-nm -D --defined-only "$1"|awk '{print $(NF-1),$NF}'|LC_ALL=C sort; }
diff <(symbols command-cache251.so) <(symbols gc251.so)
imports(){ sparc-sun-solaris2.7-nm -D --undefined-only "$1"|awk '{print $(NF-1),$NF}'|LC_ALL=C sort; }
LC_ALL=C comm -13 <(imports command-cache251.so) <(imports gc251.so) > gc251-added.txt
test ! -s gc251-added.txt
deps(){ readelf -d "$1"|grep -E 'NEEDED|SONAME|TEXTREL|RPATH|RUNPATH'; }
diff <(deps command-cache251.so) <(deps gc251.so)
