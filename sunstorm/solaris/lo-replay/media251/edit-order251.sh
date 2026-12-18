#!/bin/bash
set -euo pipefail
cd /out/media251
python3 edit-order251.py
EDIT_ORDER251=1 DIALOG251=1 LINGU_DEMAND251=1 SST251_NATIVE=1 SST251_HIDE=1 SST251_ORDER=1 TEXT_READ251=1 COMMAND_CACHE251=1 python3 merge251.py
sparc-sun-solaris2.7-strip --strip-unneeded -o edit-order251.so /tmp/desktop251-local/edit-order251/libsofficeapp.so
symbols(){ readelf --dyn-syms -W "$1" |awk '$1~/^[0-9]+:$/ {print $4,$5,$6,($7=="UND"?"import":"defined"),$8}'|LC_ALL=C sort; }
diff <(symbols dialog251.so) <(symbols edit-order251.so)
deps(){ readelf -d "$1"|grep -E 'NEEDED|SONAME|TEXTREL|RPATH|RUNPATH'; }
diff <(deps dialog251.so) <(deps edit-order251.so)
cmp /tmp/desktop251-local/{dialog251,edit-order251}/members
