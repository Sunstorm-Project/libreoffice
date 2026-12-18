#!/bin/bash
set -euo pipefail
cd /out/media251/locks
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
opts=(-mcpu=v7 -Os -std=gnu11 -D_REENTRANT -D__EXTENSIONS__ -Wno-implicit-int -nostdinc -isystem "$($cc -print-file-name=include)")
for sdk in 251 7;do
  flags=(-isystem "$u/include")
  if [[ $sdk == 7 ]];then flags=(-DSOL7 -isystem /opt/sysroot-build/usr/include);fi
  "$cc" "${opts[@]}" "${flags[@]}" -c abi.c -o "abi$sdk.o"
  sparc-sun-solaris2.7-objcopy -O binary -j .staticlock "abi$sdk.o" "init$sdk.bin"
done
test "$(wc -c <init251.bin)" -eq 64
cmp init251.bin init7.bin
cmp init251.bin <(head -c 64 /dev/zero)
echo 'static initializers both 64 zero bytes, alignment 8, offsets 0 4 8 32 48'
for c in rw251 test; do
  "$cc" "${opts[@]}" -isystem "$u/include" -fPIC -Werror=incompatible-pointer-types -c "$c.c" -o "$c.o"
done
link=(-mcpu=v7 -nostdlib -L"$u/lib" -Wl,-rpath-link,"$u/lib" -Wl,-z,defs)
"$cc" "${link[@]}" -shared -Wl,-soname,librw251.so -o librw251.so rw251.o -lthread -lc -lgcc
"$cc" "${link[@]}" "$($cc -print-file-name=crt1.o)" "$($cc -print-file-name=crti.o)" test.o "$($cc -print-file-name=crtn.o)" -L. -lrw251 -lthread -lc -lgcc -o test-rw251
for obj in librw251.so test-rw251;do
 sparc-sun-solaris2.7-readelf -d "$obj" |grep NEEDED
 sparc-sun-solaris2.7-readelf -V "$obj"
 sparc-sun-solaris2.7-nm -D "$obj" |grep rw
done
