#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Pass the actual prior and candidate helper sources and a private output directory.
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
includes=$(realpath "$1/cppuhelper/source")
registry=$(realpath "$2")
old=$(realpath "$3")
new=$(realpath "$4")
mkdir "$5"
cd "$5"
w=/tmp/check/workdir_for_build
lib=/tmp/check/instdir_for_build/program
export LD_LIBRARY_PATH="$lib" UBSAN_OPTIONS=halt_on_error=1
python3 -IB - "$m" "$registry" <<'PYTHON'
from pathlib import Path
import runpy, sys
import xml.etree.ElementTree as ET

# Derive ranges independently of the generated service bank. Splitting a
# component changes its boundaries without changing implementation order.
ends = []
count = 0
for part in ('services.rdb','services/services.rdb'):
    for component in ET.parse(Path(sys.argv[2])/part).getroot():
        if not len(component):
            raise ValueError(('empty installed component',component.attrib))
        count += len(component)
        ends.append(str(count))
    if part == 'services.rdb' and (len(ends),count) != (9,32):
        raise ValueError('review URE bootstrap')
if count != 871:
    raise ValueError('review installed service inventory')
Path('component-ends.hxx').write_text(
    'constexpr std::size_t componentEnds251[] = {' + ','.join(ends) + '};')

runpy.run_path(str(Path(sys.argv[1])/'xml-reader251.py'))['generate'](Path('/src'),Path('reader'))
PYTHON
for mode in old new; do
    source=${!mode}
    test "$(grep -c '^class ContentEnumeration:' "$source")" = 1
    sed '/^class ContentEnumeration:/,$d' "$source" >"$mode.cxx"
    echo '}' >>"$mode.cxx"
    cat "$m/check-service-xml251.cxx" >>"$mode.cxx"
    c++ -std=c++20 -O1 -fsanitize=address,undefined -fno-omit-frame-pointer -no-pie \
        -Ireader -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 -DLIBO_INTERNAL_ONLY \
        -I"$includes" -I/src/cppuhelper/inc -I/src/cppuhelper/source -I/src/include \
        -I/tmp/check/config_build -I"$w/UnoApiHeadersTarget/cppuhelper/comprehensive" \
        -I"$w/UnoApiHeadersTarget/udkapi/comprehensive" -I"$w/UnoApiHeadersTarget/offapi/comprehensive" \
        -I"$w/UnpackedTarball/boost" "$mode.cxx" -L"$lib" -DLO_DLLIMPLEMENTATION_XMLREADER \
        reader/span.cxx reader/xmlreader.cxx /src/xmlreader/source/pad.cxx \
        -l:libuno_cppuhelpergcc3.so.3 -l:libuno_salhelpergcc3.so.3 -l:libuno_cppu.so.3 \
        -l:libuno_sal.so.3 -o "$mode"
    "./$mode" suite "file://$registry/services.rdb" "file://$registry/services/services.rdb" \
        >"$mode.dump" 2>"$mode.stats" || { tail -25 "$mode.stats";exit 1; }
    test -s "$mode.dump"
    echo "$mode registry lifetime"
    "./$mode" lifetime "file://$registry/services.rdb" "file://$registry/services/services.rdb"
done
cmp old.dump new.dump
python3 -IB "$m/check-service-xml251.py" "$registry"
