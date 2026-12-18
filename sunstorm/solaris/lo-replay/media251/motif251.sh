#!/bin/bash
set -eu
cd /out/media251
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
s=/opt/sysroot-build/usr
flags=(-std=gnu89 -mcpu=v7 -Os -Wall -Werror -fPIC -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$u/include" -isystem "$s/dt/include" -isystem "$s/openwin/include")
"$cc" "${flags[@]}" -c motif251.c -o motif251.o
"$cc" "${flags[@]}" -c motif-host251.c -o motif-host251.o
"$cc" "${flags[@]}" -DMENU251_TEST -nostdlib "$($cc -print-file-name=crt1.o)" "$($cc -print-file-name=crti.o)" motif251.c "$s/dt/lib/libXm.so.3" -L"$u/openwin/lib" -L"$u/lib" -Wl,--allow-shlib-undefined -lXt -lX11 -lc -lgcc "$($cc -print-file-name=crtn.o)" -o menu251
readelf -d menu251 | grep NEEDED
