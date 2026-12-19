#!/bin/bash
# Build the optional registry readers against the current ordered helper link.
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
out=${1:?absolute scratch directory}
helper=${2:?ordered helper directory}
[[ $out == /* && $helper == /* ]]
mkdir "$out"
cd /tmp/check
w=$PWD/workdir
o=/out/media251/combined
u=/tmp/lo-sdk251/usr
src=/src/unoidl/source
python3 "$m/registry-providers251.py" /src "$out"
flags=(-mcpu=v7 -mtune=cypress -Os -DCPPU_ENV=gcc3 -DNDEBUG -DOSL_DEBUG_LEVEL=0
 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64
 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -DLO_DLLIMPLEMENTATION_UNOIDL
 -fvisibility=hidden -fno-common -fstack-protector-strong -fvisibility-inlines-hidden
 -fPIC -std=c++20 -fexceptions -fno-enforce-eh-specs -DLIBO_INTERNAL_ONLY
 -I"$out" -I/src/include -I/tmp/check/config_host -I"$w/YaccTarget/unoidl/source" -I"$src"
 -I"$w/UnoApiHeadersTarget/udkapi/comprehensive")
compile() {
    local unit=$1
    shift
    sparc-sun-solaris2.7-g++ "${flags[@]}" "$@" -c -o "$out/$unit.o"
}
compile manager "$out/manager.cxx"
compile reader "$out/reader.cxx"
compile api -DSST_REGISTRY_API "$m/registry-providers251.cxx"
compile legacy -DSST_LEGACY_IDL "$m/registry-providers251.cxx"
compile source -DSST_SOURCE_IDL "$m/registry-providers251.cxx"
for unit in legacyprovider sourcefileprovider sourcetreeprovider; do
    compile "$unit" "$src/$unit.cxx"
done
compile scanner "$w/LexTarget/unoidl/source/sourceprovider-scanner.cxx"
compile parser "$w/YaccTarget/unoidl/source/sourceprovider-parser.cxx"

cc=sparc-sun-solaris2.7-gcc
crt() { "$cc" -print-file-name="$1.o"; }
link=(-mcpu=v7 -nostdlib -L"$u/lib" -Wl,--eh-frame-hdr,-rpath-link,"$u/lib:$out:$o"
      $(cat /out/media251/mutex/wrap.flags) -Wl,--wrap=sem_trywait)
deps=("$o/libstdc++.so.6" "$o/libsolcompat.so.1" -lposix4 -lpthread -lthread -ldl -lnsl -lsocket -lm -lc -lw -lgcc_eh -lgcc)
build() {
    local name=$1
    shift
    "$cc" "${link[@]}" -shared -Wl,-soname,"$name",-z,defs,-z,text "$(crt crti)" "$(crt crtbeginS)" \
        "$@" "$o/libuno_sal.so.3" "$o/libuno_salhelpergcc3.so.3" "${deps[@]}" \
        "$(crt crtendS)" "$(crt crtn)" -o "$out/$name"
    sparc-sun-solaris2.7-strip --strip-unneeded "$out/$name"
}
build libunoidllo.so "$out"/{manager,reader}.o
build libsstlegacy.so "$out"/{legacy,legacyprovider}.o "$out/libunoidllo.so" "$o/libreglo.so"
build libsstidl.so "$out"/{source,sourcefileprovider,sourcetreeprovider,scanner,parser}.o "$out/libunoidllo.so"
wrap=(-Wl,--wrap=initRegistry_Api "$out/api.o")
build libuno_cppuhelpergcc3.so.3 "-Wl,--section-ordering-file=$helper/order.ld" "@$helper/split" \
    "${wrap[@]}" -Wl,--version-script=/src/cppuhelper/source/gcc3.map \
    workdir/LinkTarget/StaticLibrary/libfindsofficepath.a "$o/libuno_cppu.so.3" "$out/libunoidllo.so" "$o/libxmlreaderlo.so"
build libbootstraplo.so "@$w/LinkTarget/Library/libbootstraplo.so.objectlist" \
    "${wrap[@]}" "$o/libuno_cppu.so.3" "$out/libuno_cppuhelpergcc3.so.3"
