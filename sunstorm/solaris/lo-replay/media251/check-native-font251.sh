#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Standalone test binary. Never add it to the editor's runtime tree.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
output=${1:?new absolute output path}
[[ $output == /* && ! -e $output && ! -L $output ]]
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
s=/opt/sysroot-build/usr
"$cc" -std=gnu89 -mcpu=v7 -Os -Wall -Werror -fPIC -nostdinc \
    -isystem "$("$cc" -print-file-name=include)" -isystem "$u/include" \
    -isystem "$s/dt/include" -isystem "$s/openwin/include" -nostdlib \
    "$("$cc" -print-file-name=crt1.o)" "$("$cc" -print-file-name=crti.o)" \
    "$here/check-native-font251.c" "$s/dt/lib/libXm.so.3" -L"$u/openwin/lib" \
    -L"$u/lib" -Wl,--allow-shlib-undefined -lXt -lX11 -lc -lgcc \
    "$("$cc" -print-file-name=crtn.o)" -o "$output"
readelf -d "$output" | grep NEEDED
