#!/bin/bash
set -eu
recipe=$(cd "$(dirname "$0")" && pwd)
root=/tmp/check
w=$root/workdir_for_build
lib=$root/instdir_for_build/program
export BRAND_BASE_DIR=file:///tmp/check/instdir
export LD_LIBRARY_PATH="$lib"
export LC_ALL=C
read -ra files < <(tr '\n' ' ' <"$w/LinkTarget/Library/libi18nlangtag.so.objectlist";echo)
objects=()
for f in "${files[@]}"; do
    if [[ $f != */languagetag/languagetag.o ]]; then objects+=("$f"); fi
done
test "${#objects[@]}" -eq 4
c++ -std=c++20 -O2 -DNDEBUG -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 -DLIBO_INTERNAL_ONLY -DI18NLANGTAG_DLLIMPLEMENTATION \
    -I/src/include -I/tmp/check/config_build -I"$w/UnoApiHeadersTarget/udkapi/normal" \
    -I"$w/UnoApiHeadersTarget/offapi/normal" -I"$w/UnpackedTarball/boost" \
    -I"$w/UnpackedTarball/icu/source/common" -I"$w/UnpackedTarball/icu/source/i18n" -I"$w/UnpackedTarball/liblangtag" \
    "$recipe/known-tags251.cxx" "${objects[@]}" \
    -L"$lib" -l:liblangtag-lo.so.1 -l:libicuuc.so.78 -l:libicui18n.so.78 -l:libuno_sal.so.3 -o known-tags251
./known-tags251 >known-tags251.txt
