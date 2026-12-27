#!/bin/bash
# Build the private interaction entry against the staged suite's core.
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
out=${1:?absolute fresh output directory}
core=${2:?SPARC libsofficeapp.so}
[[ $out == /* && $core == /* ]]
mkdir "$out"
cd /tmp/check
w=$PWD/workdir
o=/out/media251/combined
u=/tmp/lo-sdk251/usr
python3 "$m/interaction-demand251.py" /src/uui/source/interactionhandler.cxx "$out/handler.cxx"
sparc-sun-solaris2.7-g++ -mcpu=v7 -mtune=cypress -Os -DCPPU_ENV=gcc3 -DNDEBUG -DOSL_DEBUG_LEVEL=0 \
 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 \
 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -D_GLIBCXX_HAS_GTHREADS \
 -fvisibility=hidden -fno-common -fno-strict-aliasing \
 -fstack-protector-strong -fvisibility-inlines-hidden -fPIC -std=c++20 -fexceptions \
 -fno-enforce-eh-specs -DLIBO_INTERNAL_ONLY -I/src/include -I/tmp/check/config_host \
 -I"$w/UnoApiHeadersTarget/udkapi/normal" -I"$w/UnoApiHeadersTarget/offapi/normal" \
 -I"$w/UnpackedTarball/boost" -c "$out/handler.cxx" -o "$out/handler.o"
cc=sparc-sun-solaris2.7-gcc
crt() { "$cc" -print-file-name="$1.o"; }
name=libsstinteraction.so
echo '{ global: sst_interaction_handler_v1; local: *; };' > "$out/exports.map"
cmd=("$cc" -mcpu=v7 -nostdlib -L"$u/lib" -Wl,--eh-frame-hdr,-rpath-link,"$u/lib:$o" \
 $(cat /out/media251/mutex/wrap.flags) -Wl,--wrap=sem_trywait -shared -Wl,-soname,"$name",-z,defs,-z,text \
 -Wl,--version-script="$out/exports.map" "$(crt crti)" "$(crt crtbeginS)" "$out/handler.o" "$core" "$o/libuno_cppuhelpergcc3.so.3" \
 "$o/libuno_cppu.so.3" "$o/libuno_sal.so.3" "$o/libstdc++.so.6" "$o/libsolcompat.so.1" \
 -lposix4 -lpthread -lthread -ldl -lnsl -lsocket -lm -lc -lw -lgcc_eh -lgcc \
 "$(crt crtendS)" "$(crt crtn)" -o "$out/$name")
"${cmd[@]}"
if [[ -n ${SST251_PRIVATE_OUTPUT:-} ]]; then
    python3 -IB "$m/private-unwind251.py" "$name" "${cmd[@]}"
fi
sparc-sun-solaris2.7-strip --strip-unneeded "$out/$name"
wc -c "$out/$name"
