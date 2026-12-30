#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
w=/tmp/check/workdir_for_build
lib=/tmp/check/instdir_for_build/program
export LD_LIBRARY_PATH="$lib" UBSAN_OPTIONS=halt_on_error=1
output=${1:?new probe output}
[[ ! -e $output && ! -L $output ]]
c++ -std=c++20 -O1 -fsanitize=address,undefined -fno-omit-frame-pointer -no-pie \
    -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 -DLIBO_INTERNAL_ONLY \
    -I/src/include -I/tmp/check/config_build -I"$w/UnoApiHeadersTarget/udkapi/comprehensive" \
    -I"$w/UnoApiHeadersTarget/offapi/comprehensive" -I"$w/UnpackedTarball/boost" \
    "$m/check-metadata-stream251.cxx" -L"$lib" -lcomphelper -l:libuno_cppuhelpergcc3.so.3 \
    -l:libuno_salhelpergcc3.so.3 -l:libuno_cppu.so.3 -l:libuno_sal.so.3 -o "$output"
"$output"
