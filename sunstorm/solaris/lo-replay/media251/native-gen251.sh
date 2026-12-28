#!/bin/bash
set -eu
cd /out/media251
w=/tmp/check/workdir
t=$w/UnpackedTarball
flags=(-mcpu=v7 -mtune=cypress -Os -std=c++20 -fPIC -fvisibility=hidden -fvisibility-inlines-hidden -fno-strict-aliasing
-DNDEBUG -DOPTIMIZE -DOSL_DEBUG_LEVEL=0 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY -DVCL_DLLIMPLEMENTATION -DVCL_INTERNALS -D_GLIBCXX_HAS_GTHREADS
-I$t/epoxy/include -I/src/include -I/src/vcl/inc -I/src/vcl/unx/generic/dtrans -I/src/vcl/source/window -I/tmp/check/config_host -I$w/UnoApiHeadersTarget/udkapi/normal -I$w/UnoApiHeadersTarget/offapi/normal -I$w/CustomTarget/officecfg/registry -I$t/boost -I$t/cairo/src -I$t/cairo/builddir/src -I$t/harfbuzz/src -I$t/freetype/include -I$t/fontconfig -I$t/icu/source/common -I$t/icu/source/i18n -isystem /opt/sysroot-build/opt/sst/include -isystem /opt/sysroot-build/usr/openwin/include)
python3 native-gen251.py
# The X11 system warning path is part of every Motif plugin.
units=(native-drop251 native-panel native-saldisp native-salframe native-x11sys)

if [[ ${WARNING_PROBE251:-0} == 1 ]]; then
 python3 warning-probe251.py
fi
for name in "${units[@]}"; do
 src=$name
 if [[ $name == native-panel && ${WARNING_PROBE251:-0} == 1 ]]; then src=warning-probe251; fi
 sparc-sun-solaris2.7-g++ "${flags[@]}" -UVCL_DLLIMPLEMENTATION -DVCLPLUG_GEN_IMPLEMENTATION -c "$src.cxx" -o "$name.o"
done
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
s=/opt/sysroot-build/usr
flags=(-std=gnu89 -mcpu=v7 -Os -Wall -Werror -fPIC -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$u/include" -isystem "$s/dt/include" -isystem "$s/openwin/include")
flags+=(-DNATIVE_WARNING251 -DINFO_PLUGIN251 -DDIALOG_PLUGIN251)
"$cc" "${flags[@]}" -c native-panel.c -o native-widget.o
# The SDK headers are newer than the Solaris 2.5.1 runtime.
missing=$(LC_ALL=C comm -23 \
    <(sparc-sun-solaris2.7-nm -u native-widget.o | awk '$NF ~ /^_?[Xx]m/ {print $NF}' | LC_ALL=C sort -u) \
    <(readelf -Ws "$s/dt/lib/libXm.so.3" | awk '$7 != "UND" {print $8}' | LC_ALL=C sort -u))
if [[ -n "$missing" ]]; then
    echo "Motif imports unavailable on Solaris 2.5.1" >&2
    echo "$missing" >&2
    exit 1
fi
python3 native-link251.py
