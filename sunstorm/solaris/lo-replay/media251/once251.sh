#!/bin/bash
set -eu
cd /out/media251
m=$PWD
o=$m/combined
u=/tmp/lo-sdk251/usr
cc=sparc-sun-solaris2.7-gcc
crt(){ "$cc" -print-file-name="$1.o"; }
flags=(-mcpu=v7 -nostdlib -L"$u/lib" -Wl,--eh-frame-hdr,-rpath-link,"$u/lib:$o" $(cat mutex/wrap.flags) -Wl,--wrap=sem_trywait)
deps=("$o/libstdc++.so.6" "$o/libsolcompat.so.1" -lposix4 -lpthread -lthread -ldl -lnsl -lsocket -lm -lc -lw -lgcc_eh -lgcc)
"$cc" "${flags[@]}" "$(crt crt1)" "$(crt crti)" "$(crt crtbegin)" once251.c "${deps[@]}" "$(crt crtend)" "$(crt crtn)" -o once251
deps=("$o/libstdc++.so.6" "$o/libsolcompat.so.1" -lposix4 -Wl,--no-as-needed -lpthread -Wl,--as-needed -lthread -ldl -lnsl -lsocket -lm -lc -lw -lgcc_eh -lgcc -lthread)
echo '{ local: _Z17__gthread_triggerv; };' >/tmp/once251.map
"$cc" "${flags[@]}" -shared -Wl,-soname,libicuuc.so.78,-z,defs,-z,text,--version-script=/tmp/once251.map "$(crt crti)" "$(crt crtbeginS)" /tmp/check/workdir/UnpackedTarball/icu/source/common/*.o icu251/libicudata.so.78 -Wl,--as-needed "${deps[@]}" "$(crt crtendS)" "$(crt crtn)" -o /tmp/icu251fixed
sparc-sun-solaris2.7-strip --strip-unneeded -o fixed251.so /tmp/icu251fixed
diff <(sparc-sun-solaris2.7-nm -D --defined-only icu251/libicuuc.so.78|awk '{print $3}'|grep -vx _Z17__gthread_triggerv|sort) <(sparc-sun-solaris2.7-nm -D --defined-only fixed251.so|awk '{print $3}'|sort)
diff <(readelf -d icu251/libicuuc.so.78|grep NEEDED) <(readelf -d fixed251.so|grep NEEDED)
