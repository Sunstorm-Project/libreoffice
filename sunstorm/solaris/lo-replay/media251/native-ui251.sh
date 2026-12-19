#!/bin/bash
set -eu
cd /out/media251
w=/tmp/check/workdir
t=$w/UnpackedTarball
flags=(-mcpu=v7 -mtune=cypress -Os -std=c++20 -fPIC -fvisibility=hidden -fvisibility-inlines-hidden -fno-strict-aliasing
-DNDEBUG -DOPTIMIZE -DOSL_DEBUG_LEVEL=0 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY -DVCL_DLLIMPLEMENTATION -DVCL_INTERNALS -D_GLIBCXX_HAS_GTHREADS
-I$t/epoxy/include -I/src/include -I/src/vcl/inc -I/src/vcl/unx/generic/dtrans -I/tmp/check/config_host -I$w/UnoApiHeadersTarget/udkapi/normal -I$w/UnoApiHeadersTarget/offapi/normal -I$w/CustomTarget/officecfg/registry -I$t/boost -I$t/cairo/src -I$t/cairo/builddir/src -I$t/harfbuzz/src -I$t/freetype/include -I$t/fontconfig -I$t/icu/source/common -I$t/icu/source/i18n -isystem /opt/sysroot-build/opt/sst/include -isystem /opt/sysroot-build/usr/openwin/include)
python3 native-ui251.py
python3 motif-only251.py
python3 cde-only251.py
python3 icon-index251.py /tmp/check/instdir/share/config/images_colibre.zip
python3 indexed-icons251.py
source png-demand251.sh /src
cc=sparc-sun-solaris2.7-g++
for name in ImplImageTree menu menubarwindow brdwin status scrbar toolbarlayoutmanager menubarmanager closedispatcher Theme settings themecolors colorcfg appearance; do
  defs=(-I/src/vcl/source/image -I/src/framework/source/dispatch -I/src/framework/source/uielement -I/src/vcl/source/control -I/src/vcl/source/window -I/src/framework/inc -I/src/framework/source/layoutmanager -I/src/framework/source/inc -I/src/vcl/source/inc)
  if [[ "$name" = toolbarlayoutmanager || "$name" = menubarmanager || "$name" = closedispatcher ]]; then defs+=(-UVCL_DLLIMPLEMENTATION -DFWK_DLLIMPLEMENTATION); fi
  if test "$name" = Theme; then defs+=(-UVCL_DLLIMPLEMENTATION -DSFX2_DLLIMPLEMENTATION -I/src/sfx2/inc); fi
  if test "$name" = colorcfg; then defs+=(-UVCL_DLLIMPLEMENTATION -DSVT_DLLIMPLEMENTATION -I/src/svtools/inc -I/src/svtools/source/config); fi
  if test "$name" = settings; then defs+=(-I/src/vcl/source/app); fi
  first=()
  if test "$name" = appearance; then
    first=(-I/src/cui/inc -I/src/cui/source/inc -I/src/cui/source/options)
    defs+=(-UVCL_DLLIMPLEMENTATION -DCUI_DLLIMPLEMENTATION)
  fi
   if [[ "$name" = toolbarlayoutmanager || "$name" = menubarmanager || "$name" = closedispatcher ]]; then first=(-I/src/framework/inc); fi
  "$cc" "${first[@]}" "${flags[@]}" "${defs[@]}" -c "${name}251.cxx" -o "${name}251.o"
done
python3 cde-link251.py
