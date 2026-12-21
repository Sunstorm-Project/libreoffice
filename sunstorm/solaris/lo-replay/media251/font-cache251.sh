#!/bin/bash
# Run in the same Solaris 2.5.1 cross-build as watch251.sh.
set -euo pipefail
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
headers=/tmp/check/workdir/UnpackedTarball/fontconfig
p=$(cd "$1" && pwd)
src=$(cd "$(dirname "$0")" && pwd)
crt() { "$cc" -print-file-name="$1.o"; }
"$cc" -mcpu=v7 -Os -Wall -Wextra -Werror -nostdinc -isystem "$("$cc" -print-file-name=include)" \
    -isystem "$u/include" -isystem "$headers" -nostdlib "$(crt crt1)" "$(crt crti)" \
    "$src/font-cache251.c" -L"$u/lib" -Wl,-z,defs,-z,text,-rpath-link,"$u/lib:$p" \
    "$p/libfontconfig-lo.so.1.16.1" "$p/libsolcompat.so.1" -lpthread -lthread -lc -lgcc \
    "$(crt crtn)" -o "$2"
sparc-sun-solaris2.7-strip --strip-unneeded "$2"
