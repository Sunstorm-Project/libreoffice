#!/bin/bash
set -eu
cd /out/media251
w=/tmp/check/workdir
t=$w/UnpackedTarball
obj=$w/CxxObject/vcl/unx/generic/gdi/cairotextrender.o
cp /src/vcl/unx/generic/gdi/cairotextrender.cxx depth8.cxx
patch --fuzz=0 depth8.cxx <vcl8.diff
flags=(-mcpu=v7 -mtune=cypress -Os -std=c++20 -fPIC -fvisibility=hidden -fvisibility-inlines-hidden -fno-strict-aliasing
-DNDEBUG -DOPTIMIZE -DOSL_DEBUG_LEVEL=0 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY -DVCL_DLLIMPLEMENTATION -DVCL_INTERNALS -D_GLIBCXX_HAS_GTHREADS
-I$t/epoxy/include -I/src/include -I/src/vcl/inc -I/src/vcl/unx/generic/dtrans -I/tmp/check/config_host -I$w/UnoApiHeadersTarget/udkapi/normal -I$w/UnoApiHeadersTarget/offapi/normal -I$w/CustomTarget/officecfg/registry -I$t/boost -I$t/cairo/src -I$t/cairo/builddir/src -I$t/harfbuzz/src -I$t/freetype/include -I$t/fontconfig -I$t/icu/source/common -I$t/icu/source/i18n -isystem /opt/sysroot-build/opt/sst/include -isystem /opt/sysroot-build/usr/openwin/include)
sparc-sun-solaris2.7-g++ "${flags[@]}" -c depth8.cxx -o depth8.o
list=$w/LinkTarget/Library/libvcllo.so.objectlist
grep -Fq "$obj" "$list"
sed "s|$obj|$PWD/depth8.o|" "$list" >depth8.list
