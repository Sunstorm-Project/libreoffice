#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Match the host UNO build used by check-service-xml251.sh.
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
include=$(realpath "$1/cppuhelper/source")
service=$(realpath "$2/cppuhelper/source")
registry=$(realpath "$3")
control=$(realpath "$4")
trial=$(realpath "$5")
mkdir "$6"
cd "$6"
w=/tmp/check/workdir_for_build
lib=/tmp/check/instdir_for_build/program
export LD_LIBRARY_PATH="$lib"
python3 -IB "$m/check-provider-load251.py" "$registry"
python3 -IB - "$m" <<'PY'
from pathlib import Path
import runpy, sys
runpy.run_path(str(Path(sys.argv[1])/'xml-reader251.py'))['generate'](Path('/src'),Path('reader'))
PY
cp "$service"/{shlib.cxx,loadsharedlibcomponentfactory.hxx} .
flags=(-std=c++20 -O1 -fsanitize=address -fno-omit-frame-pointer -no-pie
       -Ireader -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 -DLIBO_INTERNAL_ONLY
       -I. -I"$include" -I/src/cppuhelper/inc -I/src/cppuhelper/source -I/src/include
       -I/tmp/check/config_build -I"$w/UnoApiHeadersTarget/cppuhelper/comprehensive"
       -I"$w/UnoApiHeadersTarget/udkapi/comprehensive" -I"$w/UnoApiHeadersTarget/offapi/comprehensive"
       -I"$w/UnpackedTarball/boost" -DLO_DLLIMPLEMENTATION_XMLREADER)
c++ "${flags[@]}" -c shlib.cxx /src/cppuhelper/source/{paths,compbase,unoimplbase,implbase_ex}.cxx "$m/check-provider-load251.cxx" \
    reader/span.cxx reader/xmlreader.cxx /src/xmlreader/source/pad.cxx
for mode in control trial; do
    c++ "${flags[@]}" "${!mode}" ./*.o -L"$lib" -Wl,--wrap=osl_loadModule,--export-dynamic-symbol=instance251 \
        -l:libuno_cppuhelpergcc3.so.3 -l:libuno_salhelpergcc3.so.3 -l:libuno_cppu.so.3 \
        -l:libuno_sal.so.3 -lreglo -o "$mode"
    "./$mode" "file://$PWD/providers" "file://$registry/services.rdb" \
        "file://$registry/services/services.rdb" "$mode"
done
