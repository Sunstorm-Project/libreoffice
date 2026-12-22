#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Capture only RTL allocation lifetimes in the existing native registry tests.
# Usage: bash string-trace251.sh GENERATED_CONFIGMGR NATIVE_OBJECTS REGISTRY OUT
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
tree=$(cd "$1" && pwd)
native=$(cd "$2" && pwd)
registry=$(cd "$3" && pwd)
mkdir "$4"
cd "$4"
out=$PWD
w=/tmp/check/workdir_for_build
lib=/tmp/check/instdir_for_build/program
sal=libuno_sal.so.3
cat >record.c <<'C'
#include <stdint.h>
#include <stdlib.h>
#include <unistd.h>
static void report(void *p, size_t n) {
    uint64_t pair[2] = { (uintptr_t) p, n };
    if (write(3,pair,sizeof pair) != sizeof pair) abort();
}
#ifdef MEASURE
extern size_t __real___sanitizer_get_current_allocated_bytes(void);
size_t __wrap___sanitizer_get_current_allocated_bytes(void) {
    report(NULL,0);
    return __real___sanitizer_get_current_allocated_bytes();
}
#else
void *record_string(size_t n) {
    void *p = malloc(n);
    if (!p || !n) abort();
    report(p,n);
    return p;
}
void forget_string(void *p) {
    if (p) report(p,0);
    free(p);
}
#endif
C
cc -fPIC -O2 -c record.c
cc -DMEASURE -O2 -c -o mark.o record.c
# Only the strimp translation unit owns the RTL string allocator hooks.
read -ra parts <"$w/LinkTarget/Library/$sal.objectlist"
hits=0
for i in "${!parts[@]}"; do
    if [[ ${parts[i]} == "$w/CxxObject/sal/rtl/strimp.o" ]]; then
        objcopy --redefine-sym malloc=record_string --redefine-sym free=forget_string \
            "${parts[i]}" strimp.o
        parts[i]=strimp.o
        hits=$((hits+1))
    fi
done
test "$hits" = 1

flags=(-std=c++20 -O1 -g0 -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie
       -DOSL_DEBUG_LEVEL=0 -DUNX -DLINUX -DCPPU_ENV=gcc3 -DLIBO_INTERNAL_ONLY
       -I"$tree/configmgr/source" -I/src/configmgr/inc -I/src/configmgr/source
       -I/src/include -I/tmp/check/config_build -I"$w/UnoApiHeadersTarget/udkapi/normal"
       -I"$w/UnoApiHeadersTarget/offapi/normal" -I"$w/UnpackedTarball/boost"
       -I"$w/UnpackedTarball/icu/source/common" -I"$w/UnpackedTarball/icu/source/i18n")
read -ra objects < "$tree/objects.list"
test "${#objects[@]}" = 31
for i in "${!objects[@]}";do objects[i]="$native/${objects[i]##*/}";done
export LD_LIBRARY_PATH="$out:$lib" LC_ALL=C UBSAN_OPTIONS=halt_on_error=1
for test in schema-branches filter-discovery; do
    c++ "${flags[@]}" -no-pie "$here/check-${test}251.cxx" "${objects[@]}" mark.o \
        -Wl,--wrap=__sanitizer_get_current_allocated_bytes -L"$lib" -l:libcomphelper.so \
        -l:libi18nlangtag.so -l:libxmlreaderlo.so -l:libuno_cppuhelpergcc3.so.3 \
        -l:libuno_salhelpergcc3.so.3 -l:libuno_cppu.so.3 -l:libuno_sal.so.3 -o "$test"
done
python3 -IB "$here/file-url251.py" /src/sal/osl/unx/file_url.cxx
for mode in control trial;do
    mkdir "$mode"
    ln -s "$lib/libsal_textenclo.so" "$mode/libsal_textenclo.so"
    source=/src/sal/osl/unx/file_url.cxx
    if [[ $mode == trial ]];then source=$out/file_url.cxx; fi
    c++ "${flags[@]}" -DNDEBUG -DSAL_DLLIMPLEMENTATION -fPIC -fvisibility=hidden \
        -I/src/sal/inc -I/src/sal/osl/unx -c "$source" -o "$mode/url.o"
    current=()
    urls=0
    for obj in "${parts[@]}";do
        if [[ $obj == "$w/CxxObject/sal/osl/unx/file_url.o" ]];then
            obj=$mode/url.o
            urls=$((urls+1))
        fi
        current+=("$obj")
    done
    test "$urls" = 1
    c++ -shared -fsanitize=address,undefined -Wl,-z,defs,-soname,"$sal",--version-script=/src/sal/util/sal.map \
        -o "$mode/$sal" "${current[@]}" record.o -lz -ldl -pthread
    c++ "${flags[@]}" -no-pie -I/src/sal/osl/unx "$here/check-file-url251.cxx" \
        "${current[@]}" record.o -lz -ldl -pthread -o "$mode/paths"
    for enc in 0 1 2 3 4;do
        "$mode/paths" "$enc" 3>/dev/null >"$mode/enc$enc"
        test -s "$mode/enc$enc"
        if [[ $mode == trial ]]; then cmp "control/enc$enc" "$mode/enc$enc"; fi
    done
    (cd "$mode"
     LD_LIBRARY_PATH="$PWD:$lib" python3 -IB "$here/string-trace251.py" "$registry")
done
