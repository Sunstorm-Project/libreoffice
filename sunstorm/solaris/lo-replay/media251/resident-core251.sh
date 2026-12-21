#!/bin/bash
# Reuse the matched merged-core object inventory and complete Solaris startup.
set -euo pipefail
recipe=$(cd "$(dirname "$0")" && pwd)
view=()
overlay=view-cache-link251.py
if [[ $1 == --menu-rows ]]; then
    overlay=menu-link251.py
fi
if [[ $1 == --view-cache || $1 == --menu-rows ]]; then
    [[ $# == 7 ]] || exit 2
    view=("$(cd "$2" && pwd)" "$(cd "$3" && pwd)")
    shift 3
fi
control=$(cd "$1" && pwd)
registry=$(cd "$2/services" && pwd)/services.rdb
frames=$(cd "$3" && pwd)/readonly-frames251.ld
previous=
if [[ -n ${5:-} ]]; then
    previous=$(cd "$5" && pwd)
fi
layout=
tables=
pool=()
if [[ $# == 10 ]]; then
    pool=("$(cd "$(dirname "${10}")" && pwd)/$(basename "${10}")")
fi
if [[ $# == 9 || $# == 10 ]]; then
    tables=$(cd "$8" && pwd)
    grouping=$(cd "$(dirname "$9")" && pwd)/$(basename "$9")
fi
if [[ $# == 7 || -n $tables ]]; then
    layout=$(cd "$6" && pwd)
    placement=$(cd "$(dirname "$7")" && pwd)/$(basename "$7")
elif [[ $# != 4 && $# != 5 ]]; then
    echo 'expected link inputs, optional relocation control and optional layout and data controls with orders' >&2
    exit 2
fi
mkdir "$4"
out=$(cd "$4" && pwd)
cd /tmp/check
cc=sparc-sun-solaris2.7-gcc
cxx=sparc-sun-solaris2.7-g++
u=/tmp/lo-sdk251/usr
o=/tmp/desktop251-local/lib
crt() { "$cc" -print-file-name="$1.o"; }
python3 "$recipe/resident-core251.py" "$registry" "$control/order.ld" "$out"
if [[ -n $previous ]]; then
    cmp "$previous/order.ld" "$out/order.ld"
    mv "$out/order.ld" "$out/unclustered.ld"
    python3 "$recipe/cluster-writes251.py" arrange "$previous" "$out/order.ld"
fi
if [[ -n $layout ]]; then
    python3 "$recipe/window-place251.py" prepare "$layout" "$out" "$placement"
fi
if [[ -n $tables ]]; then
    python3 "$recipe/window-place251.py" verify "$layout" "$tables"
    python3 "$recipe/data-place251.py" prepare "$tables" "$out" "$grouping"
fi
common=(-mcpu=v7 -Os -fPIC -Wall -Wextra -Werror)
"$cc" "${common[@]}" -DSST251_RESIDENT_CORE -nostdinc -isystem "$("$cc" -print-file-name=include)" \
    -isystem "$u/include" -c "$recipe/entry251.c" -o "$out/entry.o"
for src in bind dispatch; do
    "$cxx" "${common[@]}" -std=c++17 -c "$out/$src.cxx" -o "$out/$src.o"
done
shared=(-mcpu=v7 -nostdlib -Wl,-z,defs,-z,text,--eh-frame-hdr)
"$cc" "${shared[@]}" -shared -Wl,-soname,libsofficeapp.so \
    "$out/dispatch.o" -o "$out/libsofficeapp.so"
python3 - "$control/inputs" "$out" "$(crt crti)" "$(crt crtbeginS)" "$(crt crtendS)" "$(crt crtn)" <<'PY'
from pathlib import Path
import sys
src,out = map(Path, sys.argv[1:3])
a,b,c,d = sys.argv[3:]
items = src.read_text().split()
if (items[:1] != [a] or Path(items[1]).name != 'runs.o' or items[2] != b
        or items[-2:] != [c,d] or not all(Path(x).name != 'libsofficeapp.so' for x in items)):
    raise ValueError('unexpected merged link')
(out/'body').write_text('\n'.join(items[3:-2])+'\n')
PY
if (( ${#view[@]} )); then
    python3 "$recipe/$overlay" prepare "${view[0]}" "$out" "${view[1]}"
    pool=("${view[0]}/pool.bin")
fi
if (( ${#pool[@]} )); then
    cp "${pool[0]}" "$out/pool.bin"
    (cd "$out" && sparc-sun-solaris2.7-as -32 -Av7 --fatal-warnings \
        -o pool.o "$recipe/data-pool251.s")
fi
link_desktop() {
    local extra=()
    if (( ${#pool[@]} )) && [[ $1 == "$out" ]]; then
        extra=(-Wl,-u,sst_pool_anchor "$out/pool.o")
    fi
    local out=$1
    shift
    "$cc" "${shared[@]}" -no-pie -Wl,-E,--gc-sections,--wrap=main,--wrap=soffice_main,--wrap=_Unwind_Resume \
        -Wl,-T,"$frames",--section-ordering-file="$out/order.ld",--version-script="$control/maps/libsofficeapp.so.map" \
        -L"$u/lib" -L"$u/openwin/lib" -Wl,-rpath-link,"$u/lib:$u/openwin/lib:$o" \
        $(cat /out/media251/mutex/wrap.flags) -Wl,--wrap=sem_trywait \
        "$(crt crt1)" "$(crt crti)" "$(crt crtbegin)" "${extra[@]}" "$out/entry.o" "$out/bind.o" \
        @workdir/LinkTarget/Executable/soffice.bin.objectlist "@$out/body" "$out/libsofficeapp.so" \
        "$(crt crtend)" "$(crt crtn)" "$@"
}
link_desktop "$out" -Wl,-Map="$out/exec.map" -o "$out/exec"
sparc-sun-solaris2.7-strip --strip-unneeded -o "$out/soffice.bin" "$out/exec"
sparc-sun-solaris2.7-strip --strip-unneeded "$out/libsofficeapp.so"
sha256sum "$out/soffice.bin" "$out/libsofficeapp.so"

if [[ -n $previous ]]; then
    cmp "$previous/body" "$out/body"
    cmp "$previous/libsofficeapp.so" "$out/libsofficeapp.so"
    python3 "$recipe/cluster-writes251.py" verify "$previous" "$out"
fi
if [[ -n $tables ]]; then
    # The audit copy retains the relocation sites for the old layout.
    # Only the ordinary stripped link goes into the installed package.
    link_desktop "$tables" -Wl,--emit-relocs -o "$out/reference"
    python3 "$recipe/data-place251.py" verify "$tables" "$out" "$out/reference" "${pool[@]}"
elif [[ -n $layout ]]; then
    python3 "$recipe/window-place251.py" verify "$layout" "$out"
fi
if (( ${#view[@]} )); then
    python3 "$recipe/$overlay" verify "${view[0]}" "$out" "${view[1]}"
fi
