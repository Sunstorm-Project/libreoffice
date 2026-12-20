#!/bin/bash
# Run inside scratch with host/lib, redland/src and generated query sources.
set -euo pipefail
unset SST251_PRELOAD_RASQAL
lib=$PWD/host/lib
dest=$(mktemp -d "$PWD/probe.XXXXXXXX")
mkdir "$dest/partial"
ln -s "$lib/libraptor2-lo.so.0" "$dest/"
cc=(gcc -DHAVE_CONFIG_H -DLIBRDF_INTERNAL=1 -Iredland/src -Ihost/include/raptor2 -Ihost/include/rasqal -O1 -fPIC)
files=()
for o in redland/src/.libs/*.o;do
    n=$(basename "$o" .o)
    case "$n" in
        rdf_query|rdf_init|rdf_query_results|rdf_query_rasqal)
            "${cc[@]}" -c "$n.c" -o "$dest/$n.o"
            files+=("$dest/$n.o");;
        *) files+=("$o");;
    esac
done
test "${#files[@]}" = 36
for mode in control demand;do
    if test "$mode" = control;then
        inputs=(redland/src/.libs/*.o -lrasqal)
    else
        inputs=("${files[@]}")
    fi
    "${cc[@]}" check-query.c "${inputs[@]}" -L"$lib" -lraptor2 -lxml2 -ldl -lm -o "$dest/$mode"
    LD_LIBRARY_PATH="$lib" "$dest/$mode" "$mode"
done
LD_LIBRARY_PATH="$lib" "$dest/demand" unused
SST251_PRELOAD_RASQAL=1 LD_LIBRARY_PATH="$lib" "$dest/demand" preload
LD_LIBRARY_PATH="$dest" "$dest/demand" missing
echo 'void rasqal_new_world(void) {}' | gcc -shared -fPIC -x c - -o "$dest/partial/librasqal-lo.so.3"
LD_LIBRARY_PATH="$dest/partial:$dest" "$dest/demand" missing
