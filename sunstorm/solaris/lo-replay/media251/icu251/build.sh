#!/bin/bash
set -eu
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
m=/out/media251
o=$m/combined
crt() { "$cc" -print-file-name="$1.o"; }
link=(-mcpu=v7 -nostdlib -L"$u/lib" -Wl,--eh-frame-hdr,-rpath-link,"$u/lib:$o" $(cat "$m/mutex/wrap.flags") -Wl,--wrap=sem_trywait)
set -o pipefail
cd "$m/icu251"
src=/tmp/check/workdir/UnpackedTarball/icu/source
deps=("$o/libstdc++.so.6" "$o/libsolcompat.so.1" -lposix4 -Wl,--no-as-needed -lpthread -Wl,--as-needed -lthread -ldl -lnsl -lsocket -lm -lc -lw -lgcc_eh -lgcc -lthread)
build(){
 name=libicu$1.so.78
 shift
 if [[ "$name" == libicudata* ]]; then
 "$cc" "${link[@]}" -shared -Wl,-soname,"$name",-z,defs,-z,text "$@" -o "$name"
 else
 "$cc" "${link[@]}" -shared -Wl,-soname,"$name",-z,defs,-z,text "$(crt crti)" "$(crt crtbeginS)" "$@" -Wl,--as-needed "${deps[@]}" "$(crt crtendS)" "$(crt crtn)" -o "$name"
 fi
 for path in "/tmp/check/instdir/program/$name" "$name"; do
   sparc-sun-solaris2.7-nm -D --defined-only "$path" | awk '{print $3}' | LC_ALL=C sort > "$name.$(basename "$(dirname "$path")").exports"
 done
 diff -u "$name.program.exports" "$name...exports" >"$name.diff" || head -20 "$name.diff"
 readelf -dV "$name" >"$name.audit"
 grep -E 'NEEDED|SONAME|Name:' "$name.audit"
}
sparc-sun-solaris2.7-objcopy --update-section .rodata="$src/data/out/icudt78b.dat" "$src/data/out/tmp/icudt78b_dat.o" fixed.o
build data fixed.o
mkdir -p test
ln -sfn .. test/program
bash /out/verify-icu.sh "$PWD/test"
build uc "$src"/common/*.o ./libicudata.so.78
build i18n "$src"/i18n/*.o ./libicuuc.so.78 ./libicudata.so.78
