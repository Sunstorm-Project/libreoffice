#!/bin/bash
set -eu
cd /out/media251
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
"$cc" -mcpu=v7 -D_REENTRANT -fexceptions -Os -Wall -Werror -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$u/include" -nostdlib -shared -Wl,-init,start_sample -fPIC census251.c -L"$u/lib" -lthread -ldl -lc -lgcc -o census251.so
