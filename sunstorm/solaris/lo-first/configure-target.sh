#!/bin/bash
set -eu
cd /tmp
export PATH=/opt/cross/bin:$PATH
t=sparc-sun-solaris2.7
export CC=$t-gcc CXX=$t-g++ AR=$t-ar RANLIB=$t-ranlib NM=$t-nm STRIP=$t-strip
export CFLAGS="-mcpu=v7 -mtune=cypress -Os"
if [[ ${STAGE:-} == gui ]]; then export CFLAGS="$CFLAGS -Wno-error=implicit-int"; fi
export CXX="$t-g++ -mcpu=v7 -mtune=cypress -Os"
export PKG_CONFIG_FOR_BUILD=/tmp/host-pkg
printf '%s\n' '#!/bin/sh' 'unset PKG_CONFIG_SYSROOT_DIR PKG_CONFIG_LIBDIR' 'exec /usr/bin/pkg-config "$@"' >"$PKG_CONFIG_FOR_BUILD"
chmod +x "$PKG_CONFIG_FOR_BUILD"
export PKG_CONFIG_LIBDIR=/opt/sysroot-build/opt/sst/lib/pkgconfig PKG_CONFIG_SYSROOT_DIR=/opt/sysroot-build
mapfile -t opts <profile
cd check
bash configure --srcdir=/src --host=$t --build=$(gcc -dumpmachine) "${opts[@]}" >progress.log 2>&1 || { tail -10 progress.log; exit 1; }
