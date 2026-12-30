#!/bin/bash
# Link the actual generated configmgr objects against the native build libraries.
set -euo pipefail
# Usage: bash check-filter-discovery251.sh trial empty-output registry prior|current|fields|handoff|routes|sparse|sharing|detection|compact [original shared]
here=$(cd "$(dirname "$0")" && pwd)
tree=$(cd "$1" && pwd)
out=$(cd "$2" && pwd)
w=/tmp/check/workdir_for_build
lib=/tmp/check/instdir_for_build/program
export LD_LIBRARY_PATH="$lib"
export LC_ALL=C
test -z "$(find "$out" -mindepth 1 -print -quit)"
test "$3" = "$(cd "$3" && pwd)"
cd "$out"
flags=(-std=c++20 -O1 -g0 -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie
       -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 -DLIBO_INTERNAL_ONLY
       -I"$tree/configmgr/source" -I/src/configmgr/inc -I/src/configmgr/source
       -I/src/include -I/tmp/check/config_build -I"$w/UnoApiHeadersTarget/udkapi/normal"
       -I"$w/UnoApiHeadersTarget/offapi/normal" -I"$w/UnpackedTarball/boost"
       -I"$w/UnpackedTarball/icu/source/common" -I"$w/UnpackedTarball/icu/source/i18n")
read -ra objects < "$tree/objects.list"
test "${#objects[@]}" = 31
for obj in "${objects[@]}";do
    test "$(dirname "$obj")" = "$tree/configmgr/source"
done
libraries=(-L"$lib" -l:libcomphelper.so -l:libi18nlangtag.so -l:libxmlreaderlo.so
           -l:libuno_cppuhelpergcc3.so.3 -l:libuno_salhelpergcc3.so.3 -l:libuno_cppu.so.3
           -l:libuno_sal.so.3)
test -d "$3/res"
export CONFIGURATION_LAYERS="xcsxcu:file://$3 res:file://$3"
printf '%s\n' "${objects[@]/%.o/.cxx}" | xargs -P4 -n1 c++ "${flags[@]}" -c
if [[ $4 == routes || $4 == sparse ]]; then
    # Reuse the same generated configuration objects in both processes.
    check_routes() {
        local cache=$1/filter/source/config/cache log=$2
        python3 "$here/check-filter-url251.py" "$cache" routes.cxx
        c++ "${flags[@]}" -I"$cache" -no-pie routes.cxx "$cache/cacheitem.cxx" \
            ./*.o "${libraries[@]}" -o test-routes
        SST251_PHASE_MARKS=1 SST251_UI_TRACE=1 UBSAN_OPTIONS=halt_on_error=1 ./test-routes \
            2>"$log" || { tail -32 "$log";exit 1; }
        grep -Fx 'urlFields251 185' "$log"
        for kind in url predicate media standard; do
            grep -Ex "typeRead251 $kind 185 [0-9]+" "$log"
        done
        grep -E '^predicateFields251 [1-9][0-9]*$' "$log"
        grep -E '^mediaField251 [1-9][0-9]*$' "$log"
    }
    if [[ $4 == sparse ]]; then
        check_routes "$5" original.log | tee original.cost
        check_routes "$6" trace.log | tee sparse.cost
        awk '/^Type directory,/ {
            if (++n==1) {a=$NF; b=$(NF-1); c=$(NF-2)}
            else if ($NF>=a || $(NF-1)>=b || $(NF-2)>=c) exit 1
        } END {if(n!=2)exit 1}' original.cost sparse.cost
    else
        check_routes "$5" trace.log
        SST251_FACTORY_PROBE=1 SST251_PHASE_MARKS=1 SST251_UI_TRACE=1 UBSAN_OPTIONS=halt_on_error=1 \
            ./test-routes 2>factory.log || { tail -32 factory.log;exit 1; }
        grep -Fx 'urlFields251 370' factory.log
    fi
    exit 0
fi
if [[ $4 == sharing || $4 == detection || $4 == compact ]]; then
    check=$here/check-filter-${4}251.py
    if [[ $4 == compact ]]; then check=$here/check-filter-sharing251.py; fi
    if [[ $4 == detection ]]; then libraries+=(-l:libtllo.so); fi
    for f in "${objects[@]}"; do test -f "${f##*/}"; done
    for pair in "original:$5" "shared:$6"; do
        name=${pair%%:*}
        cache=${pair#*:}/filter/source/config/cache
        python3 "$check" "$cache" "$name.cxx"
        c++ "${flags[@]}" -I"$cache" -no-pie "$name.cxx" "$cache/cacheitem.cxx" \
            ./*.o "${libraries[@]}" -o "test-$name"
    done
    if [[ $4 == compact ]]; then
        python3 "$check" --compact
    else
        python3 "$check" --compare
    fi
    exit 0
fi
if [[ $4 == handoff ]]; then
    flags+=(-DSST251_SECOND_READER)
    expected='filters=243 types=370 reuse=428 expanded=428 direct=0'
    indexed=613
else
    expected='filters=243 types=185 reuse=428 expanded=428 direct=0'
    indexed=428
fi
c++ "${flags[@]}" -no-pie "$here/check-filter-discovery251.cxx" ./*.o \
    "${libraries[@]}" -o test-discovery
SST251_UI_TRACE=1 UBSAN_OPTIONS=halt_on_error=1 ./test-discovery >counts.log 2>trace.log || { tail -32 trace.log;exit 1; }
cat counts.log
case "$4" in
    prior) grep -Ex 'live properties ([0-9]+) [0-9]+ ([0-9]+) \2' counts.log
           test "$(grep -c '^record251 ' trace.log)" = 428
           if grep -q '^discovery251 ' trace.log; then exit 1; fi ;;
    current|fields|handoff) grep -Ex 'live properties ([0-9]+) \1 \1 [0-9]+' counts.log
             grep -Fx "discovery251 $expected" trace.log ;;
    *) exit 2 ;;
esac
if [[ $4 == fields || $4 == handoff ]];then
    grep -Fx "discovery251 indexed=$indexed" trace.log
    # A registry argument may itself be a symlink. Copy its contents,
    # then verify the mutation target is private before injecting damage.
    mkdir damaged
    cp -R "$3/." damaged/
    test -f damaged/writer.xcd && test ! -L damaged/writer.xcd &&
        test ! damaged/writer.xcd -ef "$3/writer.xcd" || exit 1
    python3 - <<'PY'
from pathlib import Path
import re
p = Path('damaged/writer.xcd')
data = p.read_bytes()
pattern = rb'(<node oor:name="writer8" [^>]*sst-fields251="[0-9]+:)[0-9]+(,[0-9]+:[0-9]+,[0-9]+:[0-9]+,[0-9]+:[0-9]+,[0-9]+">)'
after, hits = re.subn(pattern, rb'\g<1>65535\2', data)
assert hits == 1
p.write_bytes(after)
PY
    CONFIGURATION_LAYERS="xcsxcu:file://$out/damaged res:file://$out/damaged" \
        UBSAN_OPTIONS=halt_on_error=1 ./test-discovery bad index
fi
mkdir -p overlay/res
python3 - "$here/filter-records251.py" <<'PY'
import runpy
import sys
from pathlib import Path
xml = b"""<oor:data xmlns:oor="http://openoffice.org/2001/registry">
<oor:component-data oor:package="org.openoffice.TypeDetection" oor:name="Filter">
<node oor:name="Filters">
<node oor:name="writer8">
<prop oor:name="Type"><value>layer-value</value></prop>
<prop oor:name="TemplateName"><value oor:external="test.missing optional"/></prop>
</node>
<node oor:name="calc8">
<prop oor:name="FilterService"><value oor:external="test.missing service"/></prop>
</node>
<node oor:name="draw8">
<prop oor:name="DocumentService"><value oor:external="invalid"/></prop>
</node>
</node></oor:component-data></oor:data>"""
indexed, edits = runpy.run_path(sys.argv[1])['index'](xml)
assert len(edits) == 3
Path('overlay/res/test.xcd').write_bytes(indexed)
PY
CONFIGURATION_LAYERS="$CONFIGURATION_LAYERS res:file://$out/overlay" \
    UBSAN_OPTIONS=halt_on_error=1 ./test-discovery overlay
