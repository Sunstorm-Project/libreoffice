#!/bin/bash
# Invoke from a fresh Linux scratch directory after the replay unpack step.
set -euo pipefail
media=$(dirname "$(realpath "$0")")
t=/tmp/check/workdir/UnpackedTarball
echo "#undef PNG_SIMPLIFIED_WRITE_SUPPORTED" >pngusr.h
gcc -Os -fPIC -fvisibility=hidden -ffunction-sections -DPNG_USER_CONFIG -I. -I"$t/libpng" -I"$t/zlib" -c "$t"/libpng/{png,pngerror,pngget,pngmem,pngpread,pngread,pngrio,pngrtran,pngrutil,pngset,pngtrans,pngwio,pngwrite,pngwtran,pngwutil}.c
gcc -Os -fPIC -fvisibility=hidden -ffunction-sections -I"$t/zlib" -c "$t"/zlib/{adler32,crc32,deflate,inflate,inffast,inftrees,trees,zutil}.c
g++ -shared -fPIC -fvisibility=hidden -I"$t/libpng" -I"$t/zlib" "$media/png-provider251.cxx" ./*.o -Wl,--gc-sections,-z,defs -lm -o libsstpngwrite.so
g++ -I"$t/libpng" -I"$t/zlib" "$media/check-png-demand251.cxx" -ldl -lpng -o probe
./probe
