#!/bin/bash
set -eu
cd /out/media251/gen251
python3 prepare.py
w=/tmp/check/workdir
t=$w/UnpackedTarball
cc=sparc-sun-solaris2.7-g++
flags=(-mcpu=v7 -mtune=cypress -Os -std=c++20 -fPIC -fvisibility=hidden -fvisibility-inlines-hidden -fno-strict-aliasing
-DNDEBUG -DOPTIMIZE -DOSL_DEBUG_LEVEL=0 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY -DVCLPLUG_GEN_IMPLEMENTATION -DVCL_INTERNALS -D_GLIBCXX_HAS_GTHREADS
-I$t/epoxy/include -I/src/include -I/src/vcl/inc -I/src/vcl/unx/generic/dtrans -I/tmp/check/config_host -I$w/UnoApiHeadersTarget/udkapi/normal -I$w/UnoApiHeadersTarget/offapi/normal -I$w/CustomTarget/officecfg/registry -I$t/boost -I$t/cairo/src -I$t/cairo/builddir/src -I$t/harfbuzz/src -I$t/freetype/include -I$t/fontconfig -I$t/icu/source/common -I$t/icu/source/i18n -isystem /opt/sysroot-build/opt/sst/include -isystem /opt/sysroot-build/usr/openwin/include)
for n in i18n_xkb sm saldisp i18n_im wmadaptor X11_selection;do
 echo "$n"
 "$cc" "${flags[@]}" -c "$n.cxx" -o "$n.o" >"$n.log" 2>&1 || { head -30 "$n.log";exit 1; }
done
python3 verify.py
cp planned.list objects.list
