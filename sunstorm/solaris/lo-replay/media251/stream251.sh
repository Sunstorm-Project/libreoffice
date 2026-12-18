#!/bin/bash
set -eu
cd /out/media251
w=/tmp/check/workdir
t=$w/UnpackedTarball
src=/src/comphelper/source/streaming/memorystream.cxx
obj=$w/CxxObject/comphelper/source/streaming/memorystream.o
test "$(grep -Fc 'maData.reserve(1 * 1024 * 1024);' "$src")" = 1
sed 's/maData.reserve(1 \* 1024 \* 1024);/maData.reserve(16 * 1024);/' "$src" >stream251.cxx
sparc-sun-solaris2.7-g++ -mcpu=v7 -mtune=cypress -Os -std=c++20 -fPIC -fvisibility=hidden -fvisibility-inlines-hidden -fno-strict-aliasing \
-DNDEBUG -DOPTIMIZE -DOSL_DEBUG_LEVEL=0 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY -DCOMPHELPER_DLLIMPLEMENTATION -D_GLIBCXX_HAS_GTHREADS \
-I/src/include -I/src/comphelper/inc -I/tmp/check/config_host -I$w/UnoApiHeadersTarget/udkapi/normal -I$w/UnoApiHeadersTarget/offapi/normal -I$w/CustomTarget/officecfg/registry -I$t/boost -I$t/icu/source/common -I$t/icu/source/i18n -isystem /opt/sysroot-build/opt/sst/include -c stream251.cxx -o stream251.o
list=$w/LinkTarget/Library/libcomphelper.so.objectlist
grep -Fq "$obj" "$list"
sed "s|$obj|$PWD/stream251.o|" "$list" >stream251.list
