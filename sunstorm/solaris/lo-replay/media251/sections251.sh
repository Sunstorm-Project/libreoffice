#!/bin/bash
set -euo pipefail
cd /out/media251
SST251_NATIVE=1 SST251_HIDE=1 SST251_ORDER=1 TEXT_READ251=1 COMMAND_CACHE251=1 GC251=1 SECTIONS251=1 python3 merge251.py
sparc-sun-solaris2.7-strip --strip-unneeded -o sections251.so /tmp/desktop251-local/sections251/libsofficeapp.so
symbols(){ sparc-sun-solaris2.7-nm -D --defined-only "$1"|awk '{print $(NF-1),$NF}'|LC_ALL=C sort; }
# Review compiler-generated weak symbols against the packaged consumers
# with sections-abi251.py during ISO creation.
LC_ALL=C comm -23 <(symbols command-cache251.so) <(symbols sections251.so) > sections251-missing.txt
LC_ALL=C comm -13 <(symbols command-cache251.so) <(symbols sections251.so) > sections251-exports.txt
awk '$1!="W" && $1!="V" {exit 1}' sections251-missing.txt sections251-exports.txt
imports(){ sparc-sun-solaris2.7-nm -D --undefined-only "$1"|awk '{print $(NF-1),$NF}'|LC_ALL=C sort; }
LC_ALL=C comm -13 <(imports command-cache251.so) <(imports sections251.so) > sections251-added.txt
cat sections251-added.txt
deps(){ readelf -d "$1"|grep -E 'NEEDED|SONAME|TEXTREL|RPATH|RUNPATH'; }
diff <(deps command-cache251.so) <(deps sections251.so)
