#!/bin/bash
# Link generated cacheitem.cxx to native LibreOffice libraries from this build.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
tree=$(cd "$1/filter/source/config/cache" && pwd)
w=/tmp/check/workdir_for_build
lib=/tmp/check/instdir_for_build/program
export LD_LIBRARY_PATH="$lib"
export LC_ALL=C
exe=$(mktemp ./filter-entry251.XXXXXXXX)
trap 'if test -f "$exe";then unlink "$exe";fi' EXIT
c++ -std=c++20 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -no-pie \
    -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 -DLIBO_INTERNAL_ONLY \
    -I"$tree" -I/src/include -I/tmp/check/config_build -I"$w/UnoApiHeadersTarget/udkapi/normal" \
    -I"$w/UnoApiHeadersTarget/offapi/normal" -I"$w/UnpackedTarball/boost" \
    -I"$w/UnpackedTarball/icu/source/common" -I"$w/UnpackedTarball/icu/source/i18n" \
    "$tree/cacheitem.cxx" "$here/check-filter-entry251.cxx" \
    -L"$lib" -l:libcomphelper.so -l:libi18nlangtag.so -l:libuno_cppu.so.3 -l:libuno_sal.so.3 -o "$exe"
UBSAN_OPTIONS=halt_on_error=1 "$exe"
