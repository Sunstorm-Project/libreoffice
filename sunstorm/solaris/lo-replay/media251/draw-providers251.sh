#!/bin/bash
# Relink private SPARC objects. Leave the original Draw inputs unchanged.
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
out=${1:?absolute fresh output directory}
base=${2:?directory containing ordered Draw inputs}
version=${3:?Draw version script}
runs=${4:?SPARC relative run initializer}
[[ $out == /* && $base == /* && $version == /* && $runs == /* ]]
mkdir "$out"
w=/tmp/check/workdir
t=$w/UnpackedTarball
sparc-sun-solaris2.7-g++ -mcpu=v7 -mtune=cypress -Os -std=c++20 -fPIC \
 -fvisibility=hidden -fvisibility-inlines-hidden -fno-strict-aliasing \
 -DNDEBUG -DOPTIMIZE -DOSL_DEBUG_LEVEL=0 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 \
 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS \
 -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY \
 -D_GLIBCXX_HAS_GTHREADS -DSD_DLLIMPLEMENTATION -I/src/sd/inc -I/src/include -I/tmp/check/config_host \
 -I"$w/UnoApiHeadersTarget/udkapi/normal" -I"$w/UnoApiHeadersTarget/offapi/normal" \
 -I"$t/boost" -isystem /opt/sysroot-build/opt/sst/include \
 -c "$m/draw-providers251.cxx" -o "$out/dispatch.o"
python3 "$m/draw-providers251.py" "$out" "$base" "$version" "$runs"
