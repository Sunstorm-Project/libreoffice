#!/bin/bash
set -eu
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
d=/tmp/lo-sdk251/cxx
o=/out/media251/combined
extra=()
export_map=
if [[ $# != 0 ]]; then
    if [[ $# == 3 && $1 == --shared-unwind ]]; then
        export_map=$(realpath "$3")
        [[ -s $export_map ]] || exit 2
        set -- "$1" "$2"
    fi
    [[ $# == 2 && $1 == --shared-unwind && $2 == /* && ! -e $2 ]] || exit 2
    src=$(dirname "$(realpath "$0")")/unwind-test251.cxx
    d=$2
fi
mkdir -p "$d"; cd "$d"
crt() { "$cc" -print-file-name="$1.o"; }
if [[ $# == 2 ]]; then
    # Give only the packaged runtime a public alias at the original entry.
    # A wrapper function would add a stack frame during exception propagation.
    target=sparc-sun-solaris2.7
    "$target-ar" x "$($cc -print-file-name=libgcc_eh.a)" unwind-dw2.o
    offset=$("$target-objdump" -t unwind-dw2.o | awk '
        $2=="g" && $3=="F" && $4==".text" && $6==".hidden" && $7=="_Unwind_Resume" {print $1}')
    [[ $offset =~ ^[[:xdigit:]]+$ ]] || exit 1
    "$target-objcopy" --add-symbol "__wrap__Unwind_Resume=.text:0x$offset,global,function" unwind-dw2.o alias.o
    extra=(alias.o)
    if [[ -n ${export_map:-} ]]; then
        extra+=("-Wl,--version-script=$export_map,--gc-sections")
    fi
fi
$cc -mcpu=v7 -nostdlib $(cat /out/media251/mutex/wrap.flags) -shared -Wl,-soname,libstdc++.so.6,-z,defs,-z,text,--eh-frame-hdr -L"$u/lib" "$(crt crti)" "$(crt crtbeginS)" -Wl,--whole-archive "$($cc -print-file-name=libstdc++.a)" -Wl,--no-whole-archive "$o/libsolcompat.so.1" -Wl,-rpath-link,"$u/lib" -lposix4 -lpthread -lthread -lm -lc -lw "${extra[@]}" -lgcc_eh -lgcc "$(crt crtendS)" "$(crt crtn)" -o libstdc++.so.6 >c.log 2>&1 || { head -4 c.log;tail -3 c.log;exit 1; }
sparc-sun-solaris2.7-readelf -d libstdc++.so.6 |grep -E 'NEEDED|TEXTREL'
if [[ $# == 2 ]]; then
    common=(-mcpu=v7 -nostdlib -L"$u/lib" -Wl,--eh-frame-hdr,-z,defs,-z,text,-rpath-link,"$u/lib:$o:$d")
    deps=(./libstdc++.so.6 "$o/libsolcompat.so.1" -lposix4 -lpthread -lthread -lm -lc -lw -lgcc_eh -lgcc)
    prior=()
    for layer in inner outer; do
        lib=lib${layer}251.so
        "$target-g++" -mcpu=v7 -fPIC -Os -fexceptions -D"${layer^^}251" -c "$src" -o "$layer.o"
        "$cc" "${common[@]}" -shared -Wl,-soname,"$lib",--wrap=_Unwind_Resume             "$(crt crti)" "$(crt crtbeginS)" "$layer.o" "${prior[@]}" "${deps[@]}"             "$(crt crtendS)" "$(crt crtn)" -o "$lib"
        "$target-readelf" -Ws "$lib" | grep -q 'UND .*__wrap__Unwind_Resume$'
        if "$target-nm" "$lib" | grep -q ' _Unwind_Resume$'; then exit 1; fi
        prior=("./$lib")
    done
    "$target-g++" -mcpu=v7 -Os -fexceptions -c "$src" -o driver.o
    "$cc" "${common[@]}" "$(crt crt1)" "$(crt crti)" "$(crt crtbegin)" driver.o         "${prior[@]}" "${deps[@]}" "$(crt crtend)" "$(crt crtn)" -o unwind-test251
    exit 0
fi
cp libstdc++.so.6 "$o/"
sparc-sun-solaris2.7-g++ -mcpu=v7 -std=c++20 -Os -D_FILE_OFFSET_BITS=64 -D_REENTRANT -D__EXTENSIONS__ -c /out/media251/native/cxx-test.cxx -o cxx-test.o
$cc -mcpu=v7 -nostdlib $(cat /out/media251/mutex/wrap.flags) -L"$u/lib" -Wl,--eh-frame-hdr,-rpath-link,"$u/lib:$o" "$(crt crt1)" "$(crt crti)" "$(crt crtbegin)" cxx-test.o ./libstdc++.so.6 "$o/libsolcompat.so.1" -lposix4 -lpthread -lthread -lm -lc -lw -lgcc_eh -lgcc "$(crt crtend)" "$(crt crtn)" -o "$o/cxx-test"
