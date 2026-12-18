#!/bin/bash
set -eu
cd /out/media251
w=/tmp/check/workdir
t=$w/UnpackedTarball
python3 tag251.py
obj=$w/CxxObject/i18nlangtag/source/languagetag/languagetag.o
sparc-sun-solaris2.7-g++ -mcpu=v7 -mtune=cypress -Os -std=c++20 -fPIC -fvisibility=hidden -fvisibility-inlines-hidden -fno-strict-aliasing \
-DNDEBUG -DOPTIMIZE -DOSL_DEBUG_LEVEL=0 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY -DI18NLANGTAG_DLLIMPLEMENTATION -D_GLIBCXX_HAS_GTHREADS \
-I$t/liblangtag -I/src/include -I/src/i18nlangtag/inc -I/tmp/check/config_host -I$w/UnoApiHeadersTarget/udkapi/normal -I$w/UnoApiHeadersTarget/offapi/normal -I$w/CustomTarget/officecfg/registry -I$t/boost -I$t/icu/source/common -I$t/icu/source/i18n -isystem /opt/sysroot-build/opt/sst/include -c tag251.cxx -o tag251.o
list=$w/LinkTarget/Library/libi18nlangtag.so.objectlist
grep -Fq "$obj" "$list"
sed "s|$obj|$PWD/tag251.o|" "$list" >tag251.list
