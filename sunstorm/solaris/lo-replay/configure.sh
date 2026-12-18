#!/bin/bash
set -eu
export STAGE=gui
cd /tmp/check
cp /src/configure.ac .
aclocal -I /src/m4
autoconf -I /src
ln -sfn /opt/sysroot-build/opt/sst/lib/libXrender.so /opt/sysroot-build/usr/openwin/lib/libXrender.so
sed "/^--disable-curl$/d" /base/gui.options >/tmp/profile
echo --without-fonts >>/tmp/profile
echo --without-gssapi >>/tmp/profile
bash /base/configure-target.sh
