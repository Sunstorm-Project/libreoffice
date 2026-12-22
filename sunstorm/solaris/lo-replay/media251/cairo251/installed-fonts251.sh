#!/bin/bash
# Build the traced control, installed font rules and the SS2 layout together.
set -euo pipefail
recipes=$(cd "$(dirname "$0")" && pwd)
dest=$PWD
config=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
source <(sed -n '3p;5,14p' "$recipes/build.sh")
source <(head -5 "$recipes/deps.inc")
link+=(-Wl,-Bsymbolic-functions)
fc=libfontconfig-lo.so.1.16.1
src=$t/fontconfig/src
python3 -B "$recipes/installed-fonts251.py" "$src" "$dest" "$config"
for part in fccache fcxml;do
    cmp "$dest/control/$part.o" "$src/.libs/$part.o"
done
expat="$w/LinkTarget/StaticLibrary/libexpat.a"
provider=libsstfontrules.so
"$cc" -mcpu=v7 -Os -fPIC -Wall -Werror -I"$t/expat/lib" -c "$recipes/font-rules251.c" -o rules.o
echo '{ global: sst_font_rules_v1; local: *; };' >rules.map
rel251 "$provider" -Wl,-Bsymbolic-functions,--version-script=rules.map rules.o "$expat"
sparc-sun-solaris2.7-strip --strip-unneeded "$provider"
for mode in control trial; do
    (
        cd "$dest/$mode"
        objects=("$src"/.libs/*.o)
        for k in "${!objects[@]}";do
            case ${objects[$k]##*/} in
                fccache.o|fcxml.o) objects[$k]="$PWD/${objects[$k]##*/}";;
            esac
        done
        xml=("$expat")
        if [[ $mode == trial ]]; then xml=(-ldl); fi
        rel251 "$fc" -Wl,-u,FT_Get_Glyph,-u,FT_GlyphSlot_Embolden \
            "${objects[@]}" "$t/freetype/instdir/lib/libfreetype.a" \
            "${xml[@]}" "$w/LinkTarget/StaticLibrary/libzlib.a"
        cp "$fc" linked
        sparc-sun-solaris2.7-strip --strip-unneeded "$fc"
        sha256sum "$fc"
    )
done
python3 -B "$recipes/font-objects251.py" "$t" "$dest"
for mode in original sectioned ordered;do
    folder=$dest/$mode
    input=$folder
    order=()
    if [[ $mode == ordered ]];then
        mkdir "$folder"
        input=$dest/sectioned
        python3 -B "$recipes/graphics-layout251.py" order "$dest"
        order=(-Wl,--section-ordering-file="$dest/order.ld")
    fi
    (
        cd "$folder"
        rel251 "$fc" -Wl,-u,FT_Get_Glyph,-u,FT_GlyphSlot_Embolden \
            "${order[@]}" "@$input/fc.objects" "$input/libfreetype.a" \
            -ldl "$w/LinkTarget/StaticLibrary/libzlib.a"
        cp "$fc" linked
        sparc-sun-solaris2.7-strip --strip-unneeded "$fc"
        sha256sum "$fc"
    )
    if [[ $mode == original ]];then cmp "$dest/trial/$fc" "$folder/$fc";fi
done
python3 -B "$recipes/graphics-layout251.py" compare "$dest"
cmp "$dest/original/linked" "$dest/trial/linked"
