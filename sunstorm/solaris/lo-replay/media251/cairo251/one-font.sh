#!/bin/bash
# Build in a new scratch directory using the same pinned Cairo recipe.
set -euo pipefail
dest=$PWD
recipes=$(cd "$(dirname "$0")" && pwd)
if [[ $# != 2 && ( ( $# != 3 && $# != 4 ) || ${3-} != --bounded-glyphs ) ]]; then
    echo 'expected FLAT_DIR CONTROL_BANDS_OBJECT [--bounded-glyphs [CANDIDATE_BANDS_OBJECT]]' >&2
    exit 2
fi
budget=${3-}
if [[ $# == 4 ]]; then
    test -f "$4"
    candidate_bands=$(cd "$(dirname "$4")" && pwd)/$(basename "$4")
fi
flat=$1
bands=$2
test -f "$flat/surface.o" && test -f "$flat/visual.o" && test -f "$bands"
cd /out/media251/cairo251
source <(sed -n '3,14p;17,20p' build.sh)
fc=libfontconfig-lo.so.1.16.1
cmp "$t/freetype/objs/.libs/libfreetype.a" "$t/freetype/instdir/lib/libfreetype.a"
objects=("${objs[@]/#/$b/}")
count=0
for k in "${!objects[@]}"; do
    case "${objects[k]}" in
        */cairo-xlib-surface.c.o) objects[k]=$flat/surface.o ;;
        */cairo-xlib-visual.c.o) objects[k]=$flat/visual.o ;;
        */cairo-fallback-compositor.c.o) objects[k]=$bands ;;
        *) continue ;;
    esac
    count=$((count+1))
done
test "$count" = 3
if [[ $budget == --bounded-glyphs ]]; then
    python3 "$recipes/glyph-budget251.py" "$t/cairo/builddir" "$dest/glyphs" >"$dest/glyph-sizes.log"
fi
for mode in control shared;do
    mkdir "$dest/$mode"
    (
        cd "$dest/$mode"
        args=()
        archive=("$t/freetype/instdir/lib/libfreetype.a")
        if test "$mode" = shared;then
            if [[ -n ${candidate_bands-} && $# == 4 ]]; then
                count=0
                for k in "${!objects[@]}"; do
                    if [[ ${objects[k]} == "$bands" ]]; then
                        objects[k]=$candidate_bands
                        count=$((count+1))
                    fi
                done
                test "$count" = 1
            fi
            args=(-Wl,-u,FT_Get_Glyph,-u,FT_GlyphSlot_Embolden)
            archive=()
            if [[ $budget == --bounded-glyphs ]]; then
                count=0
                for k in "${!objects[@]}"; do
                    if [[ ${objects[k]} == */cairo-scaled-font.c.o ]]; then
                        cmp "${objects[k]}" "$dest/glyphs/control.o"
                        objects[k]="$dest/glyphs/bounded.o"
                        count=$((count+1))
                    fi
                done
                test "$count" = 1
            fi
        fi
        source <(sed -n '1,5p' /out/media251/cairo251/deps.inc)
        rel251 "$fc" "${args[@]}" "$t"/fontconfig/src/.libs/*.o "$t/freetype/instdir/lib/libfreetype.a" "$w/LinkTarget/StaticLibrary/libexpat.a" "$w/LinkTarget/StaticLibrary/libzlib.a"
        "$cc" "${link[@]}" "${begin[@]}" -Wl,-soname,libcairo-lo.so.2,-Bsymbolic-functions \
          -o libcairo-lo.so.2 "${objects[@]}" -Wl,--start-group -lpthread -lm -ldl \
          "$w/LinkTarget/StaticLibrary/libzlib.a" "$w/LinkTarget/StaticLibrary/liblibpng.a" \
          "./$fc" "${archive[@]}" "$c/libx251.so" -lX11 -lXext \
          "$o/cairo251/libXrender.so.1" "$o/cairo251/libpixman-1.so.0" "$c/libsolcompat.so.1" \
          -lthread -lc -lgcc -Wl,--end-group "${end[@]}"
        sparc-sun-solaris2.7-strip --strip-unneeded "$fc" libcairo-lo.so.2
    )
done
cmp "$flat/flat.so" "$dest/control/libcairo-lo.so.2"
