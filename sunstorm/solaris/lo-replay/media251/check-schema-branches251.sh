#!/bin/bash
# Link the actual generated configmgr objects against the native build libraries.
set -euo pipefail
# Usage: bash check-filter-discovery251.sh trial sanitized-objects previous current paths
here=$(cd "$(dirname "$0")" && pwd)
tree=$(cd "$1" && pwd)
out=$(cd "$2" && pwd)
w=/tmp/check/workdir_for_build
lib=/tmp/check/instdir_for_build/program
export LD_LIBRARY_PATH="$lib"
export LC_ALL=C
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
for file in "${objects[@]}"; do test -f "$(basename "$file")"; done
libs=(-L"$lib" -l:libcomphelper.so -l:libi18nlangtag.so -l:libxmlreaderlo.so
      -l:libuno_cppuhelpergcc3.so.3 -l:libuno_salhelpergcc3.so.3 -l:libuno_cppu.so.3
      -l:libuno_sal.so.3)
if [[ ${6:-} == controllers ]]; then
    c++ "${flags[@]}" -DSST251_CONTROLLERS -no-pie "$here/check-filter-discovery251.cxx" ./*.o "${libs[@]}" -o test-controllers
    export UBSAN_OPTIONS=halt_on_error=1 SST251_UI_TRACE=1
    for label in before after; do
        reg=$3
        if [[ $label == after ]]; then reg=$4; fi
        CONFIGURATION_LAYERS="xcsxcu:file://$reg res:file://$reg" ./test-controllers >"$label.rows" 2>"$label.trace"
        grep '^controllers ' "$label.trace"
    done
    cmp before.rows after.rows
    python3 -IB "$here/check-controller-records251.py" "$3" "$4" "$out"
    CONFIGURATION_LAYERS="xcsxcu:file://$out/broken res:file://$out/broken" ./test-controllers broken >broken.rows 2>broken.trace
    grep -v '^PopupMenu' after.rows | cmp - broken.rows
    bash "$here/check-controller-layers251.sh" "$3" "$4"
    exit 0
fi
if [[ ${6:-} == values ]]; then
    c++ "${flags[@]}" -DSST251_COMPARE_VALUES -no-pie "$here/check-filter-discovery251.cxx" ./*.o "${libs[@]}" -o test-values
    CONFIGURATION_LAYERS="xcsxcu:file://$4 res:file://$4" UBSAN_OPTIONS=halt_on_error=1 ./test-values >values.bin
    test -s values.bin
    exit 0
fi
if [[ ${6:-} == names ]]; then
    mode=()
    if grep -q 'Data::name251' "$tree/configmgr/source/valueparser.cxx"; then
        mode=(-DSST251_CHECK_NAMES)
    fi
    c++ "${flags[@]}" "${mode[@]}" -no-pie "$here/check-config-names251.cxx" ./*.o "${libs[@]}" -o test-names
    UBSAN_OPTIONS=halt_on_error=1 ./test-names
    exit 0
fi
if [[ ${6:-} == access ]]; then
    [[ $7 == prior || $7 == current ]] || exit 2
    # Root change notifications copy ElementChange values by their UNO type.
    # Only the standalone access harness needs the self-registering definition.
    c++ -I"$w/UnoApiHeadersTarget/offapi/comprehensive" "${flags[@]}" -DSST251_CHECK_ACCESS -no-pie "$here/check-filter-discovery251.cxx" ./*.o "${libs[@]}" -o test-access
    unset SST251_READ_ONLY_CHECK SST251_CHECK_OBSERVERS SST251_RELEASE_OBSERVERS
    if [[ $7 == current ]]; then export SST251_READ_ONLY_CHECK=1; fi
    CONFIGURATION_LAYERS="xcsxcu:file://$4 res:file://$4" UBSAN_OPTIONS=halt_on_error=1 \
        ./test-access check read access >access-order.log
    # A write in the listener fixture detaches the same frozen defaults
    # measured above. Give it a separate provider and process lifetime.
    if grep -q 'struct Listeners251' "$tree/configmgr/source/access.hxx"; then
        export SST251_RELEASE_OBSERVERS=1
    fi
    CONFIGURATION_LAYERS="xcsxcu:file://$4 res:file://$4" UBSAN_OPTIONS=halt_on_error=1 \
        SST251_CHECK_OBSERVERS=1 ./test-access check read access
    exit 0
fi
c++ "${flags[@]}" -no-pie "$here/check-schema-branches251.cxx" ./*.o "${libs[@]}" -o test-branches
if [[ ${6:-} == sets ]]; then
    UBSAN_OPTIONS=halt_on_error=1 python3 -IB "$here/check-schema-sets251.py" "$3" "$4" "$out/test-branches"
    exit 0
fi
if [[ ${6:-} == factories ]]; then
    fixture=$(mktemp -d "$out/factories.XXXXXXXX")
    mkdir -p "$fixture/res"
    cat >"$fixture/res/test.xcd" <<'XML'
<oor:data xmlns:oor="http://openoffice.org/2001/registry">
<oor:component-data oor:package="org.openoffice" oor:name="Setup">
<node oor:name="Office"><node oor:name="Factories"><node oor:name="com.sun.star.text.TextDocument">
<prop oor:name="ooSetupFactoryDefaultFilter"><value>Override481</value></prop>
<prop oor:name="ooSetupFactoryDocumentService"><value>Invalid481</value></prop>
</node></node></node></oor:component-data></oor:data>
XML
    UBSAN_OPTIONS=halt_on_error=1 ./test-branches --factories "$3" "$4" "$fixture"
    exit 0
fi
if [[ ${6:-} == service-trees ]]; then
    fixture=$(mktemp -d "$out/trees.XXXXXXXX")
    cp -R "$4" "$fixture/trial"
    python3 -IB "$here/check-service-trees251.py" "$3" "$fixture/trial" "$fixture/reference"
    mkdir -p "$fixture/overlay/res"
    cat >"$fixture/overlay/res/test.xcd" <<'XML'
<oor:data xmlns:oor="http://openoffice.org/2001/registry">
<oor:component-data oor:package="org.openoffice.Office" oor:name="Chart">
<node oor:name="ErrorProperties"><prop oor:name="ErrorRectangle"><value>true</value></prop></node>
</oor:component-data></oor:data>
XML
    UBSAN_OPTIONS=halt_on_error=1 ./test-branches --service-trees "$fixture/reference" "$fixture/trial" "$fixture/overlay"
    exit 0
fi
if [[ ${6:-} == toolbar ]]; then
    fixture=$(mktemp -d "$out/toolbar.XXXXXXXX")
    mkdir "$fixture/res"
    cat >"$fixture/res/test.xcd" <<'XML'
<oor:data xmlns:oor="http://openoffice.org/2001/registry">
<oor:component-data oor:package="org.openoffice.Office.UI" oor:name="ToolbarMode">
<node oor:name="Applications"><node oor:name="Calc"><node oor:name="Modes">
<node oor:name="Default"><prop oor:name="CommandArg"><value>Custom</value></prop></node>
</node></node></node></oor:component-data></oor:data>
XML
    SST251_UI_TRACE=1 UBSAN_OPTIONS=halt_on_error=1 ./test-branches --toolbar "$3" "$4" "$fixture" 2> "$fixture/trace" || { tail -25 "$fixture/trace";exit 1; }
    test "$(grep -c '^record251 .*ToolbarMode.optional ' "$fixture/trace")" = 33
    cp -R "$4" "$fixture/invalid"
    python3 -IB - "$fixture/invalid/org.openoffice.Office.UI.ToolbarMode.optional" <<'PYTHON'
from pathlib import Path
import sys
p = Path(sys.argv[1])
body = p.read_bytes()
tag = b'<prop oor:name="HasNotebookbar"><value>false</value>'
assert tag in body
p.write_bytes(body.replace(tag, tag.replace(b'false', b'bogus'), 1))
PYTHON
    UBSAN_OPTIONS=halt_on_error=1 ./test-branches --invalid-toolbar "$fixture/invalid"
    exit 0
fi
if [[ ${6:-} == cde-colors ]]; then
    fixture=$(mktemp -d "$out/colors.XXXXXXXX")
    mkdir -p "$fixture/override/res"
    cat >"$fixture/override/res/test.xcd" <<'XML'
<oor:data xmlns:oor="http://openoffice.org/2001/registry">
<oor:component-data oor:package="org.openoffice.Office" oor:name="UI">
<node oor:name="ColorScheme"><node oor:name="ColorSchemes">
<node oor:name="COLOR_SCHEME_LIBREOFFICE_AUTOMATIC">
<node oor:name="DocColor"><prop oor:name="Color"><value>1193046</value></prop></node>
</node></node></node></oor:component-data></oor:data>
XML
    UBSAN_OPTIONS=halt_on_error=1 ./test-branches --cde-colors "$3" "$4" "$fixture/override"
    exit 0
fi
if [[ -f $tree/configmgr/source/registry-words251.hxx ]]; then
    mode=()
    if grep -q 'Data::name251' "$tree/configmgr/source/valueparser.cxx"; then
        mode=(-DSST251_CHECK_NAMES)
    fi
    c++ "${flags[@]}" "${mode[@]}" -no-pie "$here/check-registry-words251.cxx" ./*.o "${libs[@]}" -o test-words
    python3 -IB - "$here" "${SST251_WORDS_REGISTRY:?expected the registry used for the word index}" "$tree/configmgr/source/valueparser.cxx" >words.txt <<'PY'
from pathlib import Path
import runpy, sys
method = 'names' if 'Data::name251' in Path(sys.argv[3]).read_text() else 'words'
keys = runpy.run_path(sys.argv[1]+'/registry-words251.py')[method](Path(sys.argv[2]))
if 'left && index[slot].tag' in Path(sys.argv[3]).read_text():
    api = runpy.run_path(sys.argv[1]+'/registry-common251.py')
    header = Path(sys.argv[3]).with_name('registry-words251.hxx').read_text()
    extended = api['literals'](header)
    if extended[:len(keys)]!=keys or api['words']['emit'](extended,api['arrange'](extended))!=header:
        raise ValueError('unexpected common registry table')
    keys = extended
print(*keys, sep='\n')
PY
    UBSAN_OPTIONS=halt_on_error=1 ./test-words <words.txt
fi
if [[ ${SST251_CHECK_KEYS:-0} == 1 ]]; then
    others=()
    for obj in "${objects[@]}"; do
        if [[ ${obj##*/} != xcuparser.o ]]; then others+=("./${obj##*/}"); fi
    done
    test "${#others[@]}" = 30
    c++ "${flags[@]}" -no-pie "$here/check-discovery-keys251.cxx" "${others[@]}" "${libs[@]}" -o test-keys
    UBSAN_OPTIONS=halt_on_error=1 ./test-keys
fi
if [[ ${SST251_CHECK_SEQUENCES:-0} == 1 ]]; then
    others=()
    for obj in "${objects[@]}"; do
        if [[ ${obj##*/} != valueparser.o ]]; then others+=("./${obj##*/}"); fi
    done
    test "${#others[@]}" = 30
    c++ "${flags[@]}" -no-pie "$here/check-config-sequences251.cxx" "${others[@]}" "${libs[@]}" -o test-sequences
    UBSAN_OPTIONS=halt_on_error=1 ./test-sequences
fi
fixture=$(mktemp -d "$out/test.XXXXXXXX")
cp -R "$4" "$fixture/bad"
python3 - "$fixture/bad/main.xcd" <<'PY'
from pathlib import Path
import re
import sys
path = Path(sys.argv[1])
s = path.read_bytes()
pat = rb'(<group oor:name="FontSize" sst-branch251=")([0-9]+)(">)'
def damage(m):
    n = int(m[2])
    invalid = n-1 if len(str(n-1)) == len(m[2]) else n+1
    assert invalid != n and len(str(invalid)) == len(m[2])
    return m[1] + str(invalid).encode() + m[3]
bad,n = re.subn(pat, damage, s)
assert n == 1 and len(bad) == len(s)
path.write_bytes(bad)
PY
mkdir -p "$fixture/override/res"
cat >"$fixture/override/res/test.xcd" <<'XML'
<oor:data xmlns:oor="http://openoffice.org/2001/registry">
<oor:component-data oor:package="org.openoffice.Office" oor:name="Common">
<node oor:name="Filter"><node oor:name="HTML"><node oor:name="Import">
<prop oor:name="NumbersEnglishUS"><value>true</value></prop>
</node></node></node>
</oor:component-data></oor:data>
XML
SST251_UI_TRACE=1 UBSAN_OPTIONS=halt_on_error=1 ./test-branches "$3" "$4" "$5" \
    "$fixture/bad" "$fixture/override" 2>branches.log || {
    tail -14 branches.log
    exit 1
}
grep -F "schema251 file://$4/main.xcd Filter " branches.log
if grep -q 'sst-scalars251' "$4/main.xcd"; then
    python3 -IB "$here/check-schema-scalars251.py" "$4" "$out/test-branches"
fi
