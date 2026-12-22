#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Run in an empty cross-build directory with the paired graphics inputs.
set -euo pipefail
recipes=$(cd "$(dirname "$0")" && pwd)
dest=$PWD
if [[ $# != 1 ]];then
    echo "Usage: $0 GRAPHICS_INPUT_DIRECTORY" >&2
    exit 2
fi
inputs=$(cd "$1" && pwd)
source <(sed -n '3p;5,14p' "$recipes/build.sh")
source <(head -5 "$recipes/deps.inc")
fc=libfontconfig-lo.so.1.16.1
ca=libcairo-lo.so.2
pi=libpixman-1.so.0

(cd "$t/cairo/builddir"
 python3 -B "$recipes/../flat-upload251.py" "$dest"
 python3 -B "$recipes/../bands251.py" "$dest")
python3 -B "$recipes/glyph-budget251.py" "$t/cairo/builddir" "$dest/glyphs" >glyphs.log
python3 -B "$recipes/glyph-slots251.py" "$t/pixman/pixman/pixman-glyph.c" glyph.c
python3 -B "$recipes/drawing-objects251.py" "$t" "$dest"

for mode in control trial sectioned ordered;do
    for lib in pixman cairo;do
        parent=$dest/$lib
        folder=$parent/$mode
        input=$folder
        order=()
        if [[ $mode == ordered ]];then
            mkdir "$folder"
            input=$parent/sectioned
            python3 -B "$recipes/graphics-layout251.py" order "$parent" "$lib"
            order=(-Wl,--section-ordering-file="$parent/order.ld")
        fi
        (
            cd "$folder"
            if [[ $lib == pixman ]]; then
                link+=(-Wl,-Bsymbolic-functions)
                rel251 "$pi" "${order[@]}" "@$input/objects"
                binary=$pi
            else
                "$cc" "${link[@]}" "${begin[@]}" -Wl,-soname,"$ca",-Bsymbolic-functions \
                  -o "$ca" "${order[@]}" "@$input/objects" -Wl,--start-group -lpthread -lm -ldl \
                  "$w/LinkTarget/StaticLibrary/libzlib.a" "$w/LinkTarget/StaticLibrary/liblibpng.a" \
                  "$inputs/shared-fonts/shared/$fc" "$c/libx251.so" -lX11 -lXext \
                  "$o/cairo251/libXrender.so.1" "$o/cairo251/libpixman-1.so.0" "$c/libsolcompat.so.1" \
                  -lthread -lc -lgcc -Wl,--end-group "${end[@]}"
                binary=$ca
            fi
            cp "$binary" linked
            sparc-sun-solaris2.7-strip --strip-unneeded "$binary"
            sha256sum "$binary"
        )
    done
    if [[ $mode == control ]];then
        cmp "$inputs/shared-fonts/shared/$ca" "$dest/cairo/control/$ca"
        cmp "$inputs/glyphs/control/$pi" "$dest/pixman/control/$pi"
    elif [[ $mode == trial ]];then
        cmp "$inputs/glyphs/trial/$pi" "$dest/pixman/trial/$pi"
    fi
done
for lib in pixman cairo;do
    python3 -B "$recipes/graphics-layout251.py" compare "$dest/$lib" "$lib"
done
mkdir ordered
cp "pixman/ordered/$pi" "cairo/ordered/$ca" ordered/
