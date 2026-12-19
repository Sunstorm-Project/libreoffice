#!/bin/bash
# Use the ordered response and section list after the signature split.
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
out=$1
base=$2
[[ $out == /* && $base == /* ]]
cd /tmp/check
python3 "$m/nss-demand251.py" /src "$out" "$base"
for unit in hash Crypto_NSS; do
w=/tmp/check/workdir
t=$w/UnpackedTarball
sparc-sun-solaris2.7-g++ -mcpu=v7 -mtune=cypress -Os -std=c++20 -fPIC \
 -fvisibility=hidden -fvisibility-inlines-hidden -fno-strict-aliasing \
 -DNDEBUG -DOPTIMIZE -DOSL_DEBUG_LEVEL=0 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 \
 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS \
 -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY \
 -D_GLIBCXX_HAS_GTHREADS -DCOMPHELPER_DLLIMPLEMENTATION -I/src/include -I"$w/CustomTarget/officecfg/registry" -I/tmp/check/config_host \
 -I"$w/UnoApiHeadersTarget/udkapi/normal" -I"$w/UnoApiHeadersTarget/offapi/normal" \
 -I"$t/boost" -I"$t/nss/dist/public/nss" -I"$t/nss/dist/out/include" -I"$t/curl/include" -isystem /opt/sysroot-build/opt/sst/include \
 -c "$out/$unit.cxx" -o "$out/$unit.o"
done
