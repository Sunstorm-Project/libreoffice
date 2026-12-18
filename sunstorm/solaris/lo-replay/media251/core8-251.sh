#!/bin/bash
set -euo pipefail
cd /out/media251/cairo251
python3 /out/media251/exact251.py
source <(sed -n '3,14p;17,20p' build.sh)
(cd "$b"; python3 "$o/core8-251.py")
lib=/out/media251/core8-251.so
objects=("${objs[@]/#/$b/}")
for k in "${!objects[@]}"; do
 if [[ ${objects[k]} == */cairo-xlib-surface.c.o ]]; then objects[k]=/tmp/core8-surface.o; fi
 if [[ ${objects[k]} == */cairo-xlib-core-compositor.c.o ]]; then objects[k]=/tmp/core8-core-compositor.o; fi
done
source <(sed -n '21p' build.sh | sed 's/-o libcairo-lo.so.2/-o "$lib"/;s|objs\[@\]/#/\$b/|objects[@]|')
sparc-sun-solaris2.7-strip --strip-unneeded "$lib"
symbols(){ sparc-sun-solaris2.7-nm -D --defined-only "$1"|awk '{print $2,$3}'|LC_ALL=C sort; }
diff <(symbols libcairo-lo.so.2) <(symbols "$lib")
deps(){ readelf -d "$1"|grep -E 'NEEDED|SONAME|TEXTREL|RPATH|RUNPATH'; }
diff <(deps libcairo-lo.so.2) <(deps "$lib")
