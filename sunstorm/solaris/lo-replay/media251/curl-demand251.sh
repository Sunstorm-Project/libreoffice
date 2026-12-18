#!/bin/bash
set -eu
cd /out/media251
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
flags=(-mcpu=v7 -Os -std=gnu11 -Wall -Werror -Dsocklen_t=int -D_REENTRANT -D__EXTENSIONS__ -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$u/include" -I/tmp/check/workdir/UnpackedTarball/curl/include)
crt(){ "$cc" -print-file-name="$1.o"; }
"$cc" "${flags[@]}" -fPIC -c curl-demand251.c -o curl-demand251.o
"$cc" -mcpu=v7 -nostdlib -shared -Wl,-soname,lo_curl.so.4,-z,defs,-z,text -L"$u/lib" "$(crt crti)" curl-demand251.o -lthread -ldl -lc "$(crt crtn)" -o lo_curl.so.4
"$cc" "${flags[@]}" -c curl-check251.c -o curl-check251.o
"$cc" -mcpu=v7 -nostdlib "$(crt crt1)" "$(crt crti)" curl-check251.o "$(crt crtn)" -L"$u/lib" -Wl,-rpath-link,"$u/lib" ./lo_curl.so.4 -lthread -ldl -lc -lgcc -o curl-check251
"$cc" -mcpu=v7 -nostdlib "$(crt crt1)" "$(crt crti)" curl-check251.o "$(crt crtn)" -L"$u/lib" -Wl,-rpath-link,"$u/lib:combined" external251/libcurl.so.4 -lthread -ldl -lc -lgcc -o curl-direct251
