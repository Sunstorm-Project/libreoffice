#!/bin/bash
set -euo pipefail
out=${1:-/out/media251/prng}
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
cd "$out"
echo 'f2789dd16c2036f8718debe6aad7679d6511c55fcaa88c36298b6e9526e278fb  src.tar' | sha256sum --check --strict
mkdir -p build
cd build
tar xf ../src.tar
python3 -IB ../wait251.py serverloop.c
objs=$(sed -n 's/^OBJS=//p' Makefile)
test -n "$objs"
for obj in $objs; do
 "$cc" -mcpu=v7 -Os -std=gnu89 -fno-builtin -Wno-implicit-int -DSOLARIS_251 -D__EXTENSIONS__ -nostdinc -isystem "$("$cc" -print-file-name=include)" -isystem "$u/include" -c "${obj%.o}.c" -o "$obj"
done
"$cc" -mcpu=v7 -nostdlib "$($cc -print-file-name=crt1.o)" "$($cc -print-file-name=crti.o)" $objs "$($cc -print-file-name=crtn.o)" -L"$u/lib" -Wl,-rpath-link,"$u/lib" -lsocket -lnsl -lc -lgcc -o ../prngd
sparc-sun-solaris2.7-readelf -d ../prngd|grep NEEDED
sparc-sun-solaris2.7-readelf -V ../prngd
"$cc" -mcpu=v7 -Os -std=gnu89 -D__EXTENSIONS__ -nostdinc -isystem "$("$cc" -print-file-name=include)" -isystem "$u/include" -c ../prngcheck.c -o prngcheck.o
"$cc" -mcpu=v7 -nostdlib "$($cc -print-file-name=crt1.o)" "$($cc -print-file-name=crti.o)" prngcheck.o "$($cc -print-file-name=crtn.o)" -L"$u/lib" -Wl,-rpath-link,"$u/lib" -lsocket -lnsl -lc -lgcc -o ../prngcheck
sparc-sun-solaris2.7-readelf -d ../prngcheck|grep NEEDED
