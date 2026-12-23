#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Compare the actual upstream and generated Pad headers with upstream methods.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
tree=$(realpath "$1")
test -s "$tree/configmgr/source/xmlreader/pad.hxx"
mkdir "$2"
cd "$2"
lib=/tmp/check/instdir_for_build/program
export LD_LIBRARY_PATH="$lib" UBSAN_OPTIONS=halt_on_error=1
for mode in prior trial; do
    include=/src/include
    if [[ $mode == trial ]]; then include=$tree/configmgr/source; fi
    c++ -std=c++20 -O1 -fsanitize=address,undefined -fno-omit-frame-pointer -no-pie \
        -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 -DLIBO_INTERNAL_ONLY \
        -I"$include" -I/src/include -I/tmp/check/config_build \
        -I/tmp/check/workdir_for_build/UnpackedTarball/boost \
        -DLO_DLLIMPLEMENTATION_XMLREADER "$here/check-xml-storage251.cxx" \
        /src/xmlreader/source/pad.cxx -L"$lib" -l:libuno_sal.so.3 -o "$mode"
    "./$mode"
done
