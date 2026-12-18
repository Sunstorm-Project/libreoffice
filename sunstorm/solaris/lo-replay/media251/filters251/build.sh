#!/bin/bash
set -euo pipefail
m=/out/media251
cd "$m/filters251"
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
w=/tmp/check/workdir
t=$w/UnpackedTarball
p=/tmp/check/instdir/program
o=$m/combined
mapfile -t wrap < "$m/mutex/wrap.flags"
begin=("$($cc -print-file-name=crti.o)" "$($cc -print-file-name=crtbeginS.o)")
end=("$($cc -print-file-name=crtendS.o)" "$($cc -print-file-name=crtn.o)")
link=(-mcpu=v7 -nostdlib -shared -L"$u/lib" -Wl,--eh-frame-hdr,-z,defs,-z,text,--as-needed,-rpath-link,"$PWD:$u/lib:$o:$m/xml251:$m/icu251" "${wrap[@]}" -Wl,--wrap=sem_trywait)
deps=("$o/libstdc++.so.6" "$o/libsolcompat.so.1" -lposix4 -Wl,--no-as-needed -lpthread -lthread -Wl,--as-needed -ldl -lnsl -lsocket -lm -lc -lw -lgcc_eh -lgcc)
z=$w/LinkTarget/StaticLibrary/libzlib.a
xml=$m/xml251/libxml2.so.16
rev=(./librevenge-stream-0.0-lo.so.0 ./librevenge-0.0-lo.so.0)
failed=0
symbols(){ sparc-sun-solaris2.7-nm -D --defined-only "$1" | awk '{print $2,$3}' |LC_ALL=C sort; }
build(){
 local name=$1 path=$2 prefix=$3
 shift 3
 local objs=("$t/$path/.libs/$prefix"*.o)
 test -f "${objs[0]}"
 printf "%s %s objects\n" "$name" "${#objs[@]}"
 if ! "$cc" "${link[@]}" -Wl,-soname,"$name" "${begin[@]}" "${objs[@]}" "$@" "${deps[@]}" "${end[@]}" -o "$name" 2>"$name.log";then
  head -6 "$name.log";failed=1;return
 fi
 symbols "$p/$name" >"$name.old"
 symbols "$name" >"$name.new"
 if ! diff -u "$name.old" "$name.new" >"$name.diff";then head -9 "$name.diff";failed=1;fi
 readelf -dV "$name" >"$name.dynamic"
 grep -F "[$name]" "$name.dynamic" |grep SONAME
 if grep -E 'librt\.so|libgcc_s|TEXTREL|RPATH|RUNPATH|VERNEED|VERSYM' "$name.dynamic"; then failed=1; fi
}
build librevenge-0.0-lo.so.0 librevenge/src/lib librevenge_0_0_la-
build librevenge-stream-0.0-lo.so.0 librevenge/src/lib librevenge_stream_0_0_la- "$z"
build liborcus-parser-0.21.so.0 liborcus/src/parser '' "$z"
build liborcus-0.21.so.0 liborcus/src/liborcus '' ./liborcus-parser-0.21.so.0 "$w/LinkTarget/StaticLibrary/libboost_iostreams.a" "$z"
build libstaroffice-0.0-lo.so.0 libstaroffice/src/lib '' "${rev[@]}" "$z"
build libwpd-0.10-lo.so.10 libwpd/src/lib '' "${rev[@]}"
build libwps-0.4-lo.so.4 libwps/src/lib '' "${rev[@]}"
build libodfgen-0.1-lo.so.1 libodfgen/src '' "${rev[@]}" "$xml"
build libmwaw-0.3-lo.so.3 libmwaw/src/lib '' "${rev[@]}" "$z"
build libetonyek-0.1-lo.so.1 libetonyek/src/lib EtonyekDocument -Wl,--whole-archive "$t/libetonyek/src/lib/.libs/libetonyek_internal.a" -Wl,--no-whole-archive "${rev[@]}" "$m/xml251/liblangtag-lo.so.1" "$xml" "$z"
build libwpg-0.3-lo.so.3 libwpg/src/lib '' ./libwpd-0.10-lo.so.10 "${rev[@]}"
exit "$failed"
