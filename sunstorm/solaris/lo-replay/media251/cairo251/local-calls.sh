#!/bin/bash
# Replay only private graphics providers in an empty cross-build directory.
set -euo pipefail
recipes=$(cd "$(dirname "$0")" && pwd)
for mode in control local; do
    mkdir "$mode"
    (
        cd "$mode"
        source <(sed -n '3p;5,14p' "$recipes/build.sh")
        if [[ "$mode" == local ]]; then
            link+=(-Wl,-Bsymbolic-functions)
        fi
        source <(sed -n '15p' "$recipes/build.sh")
        source <(sed -n '1,10p' "$recipes/deps.inc")
        fc=libfontconfig-lo.so.1.16.1
        rel251 "$fc" -Wl,-u,FT_Get_Glyph,-u,FT_GlyphSlot_Embolden \
            "$t"/fontconfig/src/.libs/*.o "$t/freetype/instdir/lib/libfreetype.a" \
            "$w/LinkTarget/StaticLibrary/libexpat.a" "$w/LinkTarget/StaticLibrary/libzlib.a"
        sparc-sun-solaris2.7-strip --strip-unneeded "$fc" libpixman-1.so.0 liblcms2.so.2 libXrender.so.1
        sha256sum *.so.*
    )
done
