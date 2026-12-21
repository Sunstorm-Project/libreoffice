#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
mkdir "$1"
cd "$1"
src=/tmp/check/workdir/UnpackedTarball/pixman
mkdir native
tar -C "$src" --exclude=./builddir -cf - . | tar -xf - -C native
file=native/pixman/pixman-glyph.c
python3 "$here/glyph-slots251.py" "$file" "$file"
meson setup host native -Dgtk=disabled -Ddemos=disabled -Dtests=enabled \
    -Dopenmp=disabled -Dlibpng=disabled -Ddefault_library=static \
    -Db_sanitize=address,undefined --buildtype=debugoptimized
ninja -C host -j2 test/glyph-test
cd host
cc -Ipixman -I../native/pixman -DHAVE_CONFIG_H -D_FILE_OFFSET_BITS=64 \
   -fsanitize=address,undefined -fno-omit-frame-pointer -std=gnu99 -O2 -g \
   -Wall -fno-strict-aliasing -no-pie -pthread "$here/check-glyph-slots251.c" \
   pixman/libpixman-1.a -lm -o check
export UBSAN_OPTIONS=halt_on_error=1
./check
test/glyph-test
