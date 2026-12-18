#!/bin/bash
set -eu
cd /out/media251
source <(head -8 native-ui251.sh)
python3 dialog251.py
python3 deferred-message251.py
python3 async-form251.py
for src in message-layout251 message-weld251; do
    sparc-sun-solaris2.7-g++ "${flags[@]}" -I/src/vcl/source/window -I/src/vcl/source/app -c "$src.cxx" -o "$src.o"
done
sparc-sun-solaris2.7-g++ "${flags[@]}" -I/src/vcl/source/window -c dialog251.cxx -o dialog251.o
DIALOG251=1 LINGU_DEMAND251=1 SST251_NATIVE=1 SST251_HIDE=1 SST251_ORDER=1 TEXT_READ251=1 COMMAND_CACHE251=1 python3 merge251.py
sparc-sun-solaris2.7-strip --strip-unneeded -o dialog251.so /tmp/desktop251-local/dialog251/libsofficeapp.so
symbols(){ sparc-sun-solaris2.7-nm -D "$1"|awk '{print $(NF-1),$NF}'|LC_ALL=C sort; }
diff <(symbols lingu-demand251.so) <(symbols dialog251.so)
deps(){ readelf -d "$1"|grep -E 'NEEDED|SONAME|TEXTREL|RPATH|RUNPATH'; }
diff <(deps lingu-demand251.so) <(deps dialog251.so)
