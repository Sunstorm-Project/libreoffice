#!/bin/bash
# Run in fresh scratch with the same compositor object as the installed suite.
set -euo pipefail
recipe=$(cd "$(dirname "$0")" && pwd)
dest=$PWD
bands=$1
[[ $bands == /* && -s $bands && ! -e $dest/control.so && ! -e $dest/flat.so ]]
cd /out/media251/cairo251
source <(sed -n '3,14p;17,20p' build.sh)
(cd "$b"; python3 "$recipe/flat-upload251.py" "$dest")
for variant in control flat; do
    lib=$dest/$variant.so
    objects=("${objs[@]/#/$b/}")
    count=0
    for k in "${!objects[@]}"; do
        case ${objects[k]} in
            */cairo-xlib-surface.c.o)
                objects[k]=/tmp/exact251/surface.o
                if [[ $variant == flat ]]; then objects[k]=$dest/surface.o; fi ;;
            */cairo-xlib-visual.c.o)
                if [[ $variant == flat ]]; then objects[k]=$dest/visual.o; fi ;;
            */cairo-fallback-compositor.c.o) objects[k]=$bands ;;
            *) continue ;;
        esac
        count=$((count+1))
    done
    test "$count" = 3
    source <(sed -n '21p' build.sh | sed 's/-o libcairo-lo.so.2/-o "$lib"/;s|objs\[@\]/#/$b/|objects[@]|')
    sparc-sun-solaris2.7-strip --strip-unneeded "$lib"
done
cd "$dest"
echo 'b56718c77c43a6978898211d2f716f435973b947402c77969509812ef01055a7  control.so' | sha256sum -c -
for variant in control flat; do
    sparc-sun-solaris2.7-nm -D "$variant.so" | awk '{print $(NF-1),$NF}' | LC_ALL=C sort >"$variant.abi"
    readelf -d "$variant.so" | grep -E 'NEEDED|SONAME|TEXTREL|RPATH|RUNPATH' >"$variant.deps"
done
cmp control.abi flat.abi
cmp control.deps flat.deps
sparc-sun-solaris2.7-size control.so flat.so
