set -eu
cc=sparc-sun-solaris2.7-gcc
cd /tmp/lo-sdk251
for platform in 251 7; do
  if [ "$platform" = 251 ]; then u=$PWD/usr; flags=""; else u=/opt/sysroot-build/usr; flags="-D_FILE_OFFSET_BITS=64"; fi
  "$cc" -mcpu=v7 -std=gnu11 -D_REENTRANT -D__EXTENSIONS__ $flags -nostdinc -isystem "$("$cc" -print-file-name=include)" -isystem "$u/include" -c /out/media251/size.c -o "size$platform.o"
  echo "$platform"
  sparc-sun-solaris2.7-nm --radix=d --print-size "size$platform.o" |grep ' B '
done
