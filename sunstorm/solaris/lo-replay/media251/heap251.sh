#!/bin/bash
# Cross-build only for the separate QEMU heap diagnostic.
set -eu
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
"$cc" -mcpu=v7 -D_REENTRANT -fno-builtin -fno-optimize-sibling-calls -Os -Wall -Werror \
    -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$u/include" \
    -nostdlib -shared -Wl,-init,start_heap,-z,defs -fPIC "$(dirname "$0")/heap251.c" \
    -L"$u/lib" -lthread -ldl -lc -lgcc -o "${1:?private output path}"
