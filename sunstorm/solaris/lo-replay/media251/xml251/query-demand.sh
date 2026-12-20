#!/bin/bash
# Build in an empty directory with the existing private XML libraries available.
set -euo pipefail
recipe=$(cd "$(dirname "$0")" && pwd)
cc=sparc-sun-solaris2.7-gcc
m=/out/media251
u=/tmp/lo-sdk251/usr
src=/tmp/check/workdir/UnpackedTarball
rdf=$src/redland/src
name=librdf-lo.so.0
test ! -e "$name"
python3 "$recipe/query-demand.py" "$rdf"
objects=()
for file in "$rdf"/.libs/*.o;do
    obj=${file##*/}
    case "$obj" in
      rdf_init.o|rdf_query.o|rdf_query_results.o|rdf_query_rasqal.o)
        "$cc" -mcpu=v7 -mtune=cypress -Os -fPIC -DHAVE_CONFIG_H -DLIBRDF_INTERNAL=1 \
          -I"$rdf" -I"$src/raptor/src" -I"$src/rasqal/src" \
          -c "${obj%.o}.c" -o "$obj"
        objects+=("$obj");;
      *) objects+=("$file");;
    esac
done
crt() { "$cc" -print-file-name="$1.o"; }
"$cc" -mcpu=v7 -nostdlib -L"$u/lib" -Wl,--eh-frame-hdr,-rpath-link,"$u/lib:$m/combined:$m/xml251:$m/icu251" \
    $(cat "$m/mutex/wrap.flags") -Wl,--wrap=sem_trywait -shared -Wl,-soname,"$name",-z,defs,-z,text \
    "$(crt crti)" "$(crt crtbeginS)" "${objects[@]}" "$m/xml251/libraptor2-lo.so.0" "$m/xml251/libxml2.so.16" \
    -Wl,--as-needed "$m/combined/libsolcompat.so.1" -lposix4 -lpthread -lthread -ldl -lnsl -lsocket -lm -lc -lw -lgcc \
    "$(crt crtendS)" "$(crt crtn)" -o "$name"
exports() { sparc-sun-solaris2.7-nm -D --defined-only "$1" | awk '{print $3}' | LC_ALL=C sort; }
diff -u <(exports "$m/xml251/$name") <(exports "$name")
sparc-sun-solaris2.7-strip --strip-unneeded "$name"
readelf -d "$name" | grep NEEDED
