#!/bin/bash
set -eu
cd /out/media251
u=/tmp/lo-sdk251/usr
cc=sparc-sun-solaris2.7-gcc
mkdir -p combined
cp native/libsolcompat.so.1 combined/
$cc -mcpu=v7 -Os -fPIC -D_REENTRANT -D__EXTENSIONS__ -std=gnu11 -c native/locale-test.c -o native/locale-test.o
$cc -mcpu=v7 -Os -fPIC -D_REENTRANT -D__EXTENSIONS__ -D_LARGEFILE64_SOURCE -std=gnu11 -c native/maptest.c -o native/maptest.o
for obj in native/maptest native/locale-test native/check files/filetest locks/test chars/chartest mutex/test7; do
 so=$obj.o
 if [ "$obj" = native/check ]; then so=/tmp/lo-sdk251/check.o; fi
 $cc -mcpu=v7 -nostdlib "$($cc -print-file-name=crt1.o)" "$($cc -print-file-name=crti.o)" "$so" "$($cc -print-file-name=crtn.o)" -L"$u/lib" -Wl,-rpath-link,"$u/lib" $(cat mutex/wrap.flags) -Wl,--wrap=sem_trywait ./combined/libsolcompat.so.1 -lposix4 -lpthread -lthread -lc -lm -lw -lgcc -o "combined/${obj##*/}"
done
