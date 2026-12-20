#!/bin/bash
# Build in new scratch against the exact generated native UI inputs.
set -euo pipefail
base=$1
dest=$PWD
[[ $base == /* && $dest != "$base" ]]
source <(head -8 /out/media251/native-ui251.sh)
cc=sparc-sun-solaris2.7-g++
build_one(){
    local name=$1 old
    local -a first=() defs=(-I/src/vcl/source/image -I/src/framework/source/dispatch
        -I/src/framework/source/uielement -I/src/vcl/source/control -I/src/vcl/source/window
        -I/src/framework/inc -I/src/framework/source/layoutmanager -I/src/framework/source/inc -I/src/vcl/source/inc)
    old=$(grep "/${name}251.o$" "$base/inputs")
    test -f "$old"
    cd "$(dirname "$old")"
    case $name in
        motif-builder) defs=(-I/src/vcl/source/app) ;;
        toolbarlayoutmanager|menubarmanager|closedispatcher)
            first=(-I/src/framework/inc)
            defs+=(-UVCL_DLLIMPLEMENTATION -DFWK_DLLIMPLEMENTATION) ;;
        settings) defs+=(-I/src/vcl/source/app) ;;
        Theme) defs+=(-UVCL_DLLIMPLEMENTATION -DSFX2_DLLIMPLEMENTATION -I/src/sfx2/inc) ;;
        colorcfg) defs+=(-UVCL_DLLIMPLEMENTATION -DSVT_DLLIMPLEMENTATION -I/src/svtools/inc -I/src/svtools/source/config) ;;
    esac
    local -a cmd=("$cc" "${first[@]}" "${flags[@]}" "${defs[@]}" -c "${name}251.cxx")
    "${cmd[@]}" -o "$dest/${name}251.control.o"
    cmp "$old" "$dest/${name}251.control.o"
    "${cmd[@]}" -ffunction-sections -o "$dest/${name}251.o"
    echo "$old" >"$dest/${name}251.input"
}
names=(motif-builder toolbarlayoutmanager menubarmanager menu menubarwindow brdwin
       status scrbar settings themecolors Theme colorcfg closedispatcher)
for ((i=0; i<${#names[@]}; i+=3)); do
    pids=()
    for name in "${names[@]:i:3}"; do
        build_one "$name" >"$dest/$name.log" 2>&1 &
        pids+=("$!")
    done
    failed=0
    for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
    test "$failed" = 0 || { cat "$dest"/*.log >&2; exit 1; }
done
