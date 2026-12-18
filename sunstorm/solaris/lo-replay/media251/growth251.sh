#!/bin/bash
set -eu
cd /out/media251
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
"$cc" -mcpu=v7 -fPIC -Os -Wall -Werror -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$u/include" -nostdlib -shared -Wl,-z,defs growth251.c -L"$u/lib" -lc -ldl -lgcc -o growth251.so
GROWTH251=1 bash formula-demand251.sh
