#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Run inside the existing cross-build container, with a fresh output directory.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
out=$(cd "$1" && pwd)
test -z "$(find "$out" -mindepth 1 -print -quit)"
[[ $# == 1 || $# == 3 ]]
if [[ $# == 3 ]]; then
    modules=$(cd "$2" && pwd)
    manager=$(cd "$(dirname "$3")" && pwd)/$(basename "$3")
fi
cd "$out"
w=/tmp/check/workdir_for_build
lib=/tmp/check/instdir_for_build/program
export LD_LIBRARY_PATH="$lib"
src=/src/framework
python3 "$here/menu-rows251.py" "$src/source/fwe/xml/menudocumenthandler.cxx" reader.cxx \
    "$src/inc/uielement/rootitemcontainer.hxx" uielement/rootitemcontainer.hxx
export URE_BOOTSTRAP="vnd.sun.star.pathname:$lib/unorc"
flags=(-std=c++20 -O1 -g0 -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie
       -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 -DLIBO_INTERNAL_ONLY
       -I"$out" -I"$src/inc" -I/src/include -I/tmp/check/config_build
       -I"$w/UnoApiHeadersTarget/udkapi/normal" -I"$w/UnoApiHeadersTarget/offapi/normal"
       -I"$w/UnpackedTarball/boost" -I"$w/UnpackedTarball/icu/source/common"
       -I"$w/UnpackedTarball/icu/source/i18n")
# GCC 14 undefined behavior instrumentation rejects constexpr arrays in properties.h.
# Restrict this exception to the unmodified upstream root container TU.
c++ "${flags[@]}" -fno-sanitize=undefined -c "$src/source/fwi/uielement/rootitemcontainer.cxx" -o root.o
c++ "${flags[@]}" -c "$src/source/fwi/helper/shareablemutex.cxx" \
    "$src/source/fwi/uielement/"{constitemcontainer,itemcontainer}.cxx
check_reader() {
    local target=$1
    shift
    c++ "${flags[@]}" "$@" -no-pie "$here/check-menu-rows251.cxx" \
    root.o shareablemutex.o constitemcontainer.o itemcontainer.o \
    -L"$lib" -l:libcomphelper.so -l:libuno_cppuhelpergcc3.so.3 -l:libuno_salhelpergcc3.so.3 \
    -l:libuno_cppu.so.3 -l:libuno_sal.so.3 -o "$target"
    UBSAN_OPTIONS=halt_on_error=1 "./$target"
}
if [[ $# == 3 ]]; then
    python3 "$here/check-menu-model251.py" "$modules" "$manager" > fixtures251.inc
    cp "$src/source/fwe/xml/menudocumenthandler.cxx" upstream.cxx
    export SST_MENU_MODULES="$modules"
    flags+=(-DMENU_INSTALLED)
    echo "Upstream reader"
    check_reader check-upstream -DMENU_UPSTREAM
fi
echo "Compact reader"
check_reader check-rows
if [[ $# == 3 ]]; then
    echo "Installed menu reader"
    cp "$src/source/fwe/xml/menuconfiguration.cxx" loader.cxx
    python3 -IB "$here/menu-stock251.py" /src reader.cxx loader.cxx
    c++ "${flags[@]}" -fsyntax-only loader.cxx
    check_reader check-installed -DMENU_STOCK
fi
