#!/bin/bash
set -eu
cd /tmp/check
cc=sparc-sun-solaris2.7-gcc
m=/out/media251
o=$m/external251
mkdir -p "$o"
u=/tmp/lo-sdk251/usr
t=workdir/UnpackedTarball
crt(){ "$cc" -print-file-name="$1.o"; }
$cc -mcpu=v7 -nostdlib -shared -Wl,-soname,libcurl.so.4,-z,defs,-z,text,--eh-frame-hdr \
  -L"$u/lib" $(cat "$m/mutex/wrap.flags") -Wl,--wrap=sem_trywait \
  "$(crt crti)" "$(crt crtbeginS)" "$t"/curl/lib/.libs/*.o "$t"/curl/lib/*/.libs/*.o \
  "$t"/openssl/libssl.a "$t"/openssl/libcrypto.a workdir/LinkTarget/StaticLibrary/libzlib.a \
  "$m"/combined/libsolcompat.so.1 -lposix4 -lpthread -lthread -ldl -lnsl -lsocket -lm -lc -lw -lgcc_eh -lgcc \
  "$(crt crtendS)" "$(crt crtn)" -o "$o/libcurl.so.4"
