#!/bin/bash
set -eu
cd /out/media251
w=/tmp/check/workdir
t=$w/UnpackedTarball
flags=(-mcpu=v7 -mtune=cypress -Os -std=c++20 -fPIC -fvisibility=hidden -fvisibility-inlines-hidden -fno-strict-aliasing
-DNDEBUG -DOPTIMIZE -DOSL_DEBUG_LEVEL=0 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY -DVCL_DLLIMPLEMENTATION -DVCL_INTERNALS -D_GLIBCXX_HAS_GTHREADS
-I$t/epoxy/include -I/src/include -I/src/vcl/inc -I/src/vcl/unx/generic/dtrans -I/tmp/check/config_host -I$w/UnoApiHeadersTarget/udkapi/normal -I$w/UnoApiHeadersTarget/offapi/normal -I$w/CustomTarget/officecfg/registry -I$t/boost -I$t/cairo/src -I$t/cairo/builddir/src -I$t/harfbuzz/src -I$t/freetype/include -I$t/fontconfig -I$t/icu/source/common -I$t/icu/source/i18n -isystem /opt/sysroot-build/opt/sst/include -isystem /opt/sysroot-build/usr/openwin/include)
sparc-sun-solaris2.7-g++ "${flags[@]}" -c motif-vcl251.cxx -o motif-vcl251.o
bash motif251.sh
sparc-sun-solaris2.7-g++ -nostdlib -r motif251.o motif-vcl251.o -o motif-adapter251.o
python3 motif-gen251.py
sparc-sun-solaris2.7-g++ "${flags[@]}" -UVCL_DLLIMPLEMENTATION -DVCLPLUG_GEN_IMPLEMENTATION -c motif-saldisp.cxx -o motif-saldisp.o
