#!/bin/bash
set -eu
mkdir -p /tmp/xr
cd /tmp/xr
tar xf /out/overlay.tar
root=/opt/sysroot-build
cp -r sysroot-overlay/usr "$root/"
mkdir -p "$root/opt/sst/lib/pkgconfig"
cp pkgconfig/*.pc "$root/opt/sst/lib/pkgconfig/"
tar xf /out/downloads/libXrender-0.9.7.tar.bz2
cd libXrender-0.9.7
cp /usr/share/misc/config.sub .
export PKG_CONFIG_SYSROOT_DIR=$root PKG_CONFIG_LIBDIR=$root/opt/sst/lib/pkgconfig
export CC=sparc-sun-solaris2.7-gcc CFLAGS="-std=gnu17 -mcpu=v7 -Os -Wno-implicit-int -Wno-implicit-function-declaration -Wno-incompatible-pointer-types"
export CPPFLAGS="-I$root/usr/openwin/include" LDFLAGS="-L$root/usr/openwin/lib"
for f in man3_printf_3 man5_attributes_5 man3_isalpha_3 man3_strcpy_3 man3_strlen_3 man1_l;do export ac_cv_file__usr_share_man_$f=no;done
./configure --host=sparc-sun-solaris2.7 --build=$(gcc -dumpmachine) --prefix=/opt/sst --enable-shared --disable-static --enable-malloc0returnsnull=yes --x-includes=$root/usr/openwin/include --x-libraries=$root/usr/openwin/lib
make -j4
make DESTDIR=$root install
cp -a "$root/opt/sst/include/X11" "$root/usr/openwin/include/"
