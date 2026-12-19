#!/bin/bash
set -eu
cd "${1:-/out/media251}"
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
"$cc" -mcpu=v7 -Os -Wall -Werror -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$u/include" -nostdlib "$($cc -print-file-name=crt1.o)" "$($cc -print-file-name=crti.o)" watch251.c -L"$u/lib" -lc -lgcc "$($cc -print-file-name=crtn.o)" -o watch251
