#!/bin/bash
set -eu
cd "${1:-/out/media251}"
source=${2:-resident251}
case "$source" in resident251|page-window251) ;; *) exit 2;; esac
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
"$cc" -mcpu=v7 -Os -Wall -Werror -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$u/include" -nostdlib "$($cc -print-file-name=crt1.o)" "$($cc -print-file-name=crti.o)" "$source.c" -L"$u/lib" -lc -lgcc "$($cc -print-file-name=crtn.o)" -o "$source"
