#!/bin/bash
# Isolated SPARC diagnostic, keep shared data and type identity interposable.
set -eu
m=/out/media251
source <(sed '/^cd /d; /^sparc-sun-solaris2.7-objcopy/,$d' "$m/icu251/build.sh")
dst=/tmp/icu-local251
mkdir -p "$dst"
cd "$dst"
lib=libicui18n.so.78
relink(){ build i18n "$src"/i18n/*.o "$m/icu251/libicuuc.so.78" "$m/icu251/libicudata.so.78"; }
relink
cmp "$lib" "$m/icu251/$lib"
cp "$lib" original
link+=(-Wl,-Bsymbolic-functions)
relink
symbols(){ readelf --dyn-syms -W "$1" | awk '$1~/^[0-9]+:$/ && NF>=8 {print $4,$5,$6,($7=="UND"?"UND":"DEF"),$8}' | LC_ALL=C sort; }
deps(){ readelf -d "$1" |grep -E 'NEEDED|SONAME|TEXTREL|RPATH|RUNPATH'; }
diff <(symbols original) <(symbols "$lib")
diff <(deps original) <(deps "$lib")
for f in original "$lib"; do
  echo "$f"
  readelf -rW "$f" |awk '/R_SPARC_/ {n[$3]++} END {for (i in n)print i,n[i]}' | sort
done
sparc-sun-solaris2.7-strip --strip-unneeded -o "$m/icu-local251.so" "$lib"
