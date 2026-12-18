#!/bin/bash
set -eu
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
m=/out/media251
o=$m/combined
crt() { "$cc" -print-file-name="$1.o"; }
link=(-mcpu=v7 -nostdlib -L"$u/lib" -Wl,--eh-frame-hdr,-rpath-link,"$u/lib:$o" $(cat "$m/mutex/wrap.flags") -Wl,--wrap=sem_trywait)
set -o pipefail
cd "$m/xml251"
src=/tmp/check/workdir/UnpackedTarball
icu=$m/icu251
build(){
 local name=$1 dir=$2
 shift 2
 local orig=/tmp/check/instdir/program/$name
 "$cc" "${link[@]}" -shared -Wl,-soname,"$name",-z,defs,-z,text,-rpath-link,"$PWD:$icu" "$(crt crti)" "$(crt crtbeginS)" "$src/$dir"/.libs/*.o "$@" -Wl,--as-needed "$o/libsolcompat.so.1" -lposix4 -lpthread -lthread -ldl -lnsl -lsocket -lm -lc -lw -lgcc "$(crt crtendS)" "$(crt crtn)" -o "$name" 2>"$name.log" || { head -4 "$name.log"; return 1; }
 for path in "$orig" "$name"; do
   sparc-sun-solaris2.7-nm -D --defined-only "$path" | awk '{print $3}' | LC_ALL=C sort > "$name.$(basename "$(dirname "$path")").exports"
 done
 diff -u "$name.program.exports" "$name...exports" >"$name.diff" || { head -6 "$name.diff"; return 1; }
 readelf -dV "$name" >"$name.audit"
 grep -E 'SONAME|Name:' "$name.audit"
}
xml=./libxml2.so.16
build libxml2.so.16 libxml2
build libxslt.so.1 libxslt/libxslt -Wl,--version-script,"$src/libxslt/libxslt/libxslt.syms" "$xml"
build libexslt.so.0 libxslt/libexslt ./libxslt.so.1 "$xml"
build liblangtag-lo.so.1 liblangtag/liblangtag "$src"/liblangtag/extensions/.libs/*.o "$xml"
build libraptor2-lo.so.0 raptor/src "$icu/libicuuc.so.78" "$xml"
build librasqal-lo.so.3 rasqal/src "$src"/rasqal/lib{mtwist,sv}/.libs/*.o ./libraptor2-lo.so.0
build librdf-lo.so.0 redland/src ./libraptor2-lo.so.0 "$xml" ./librasqal-lo.so.3
