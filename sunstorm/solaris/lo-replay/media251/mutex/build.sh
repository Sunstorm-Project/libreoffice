#!/bin/bash
set -euo pipefail
cd /out/media251/mutex
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
opts=(-mcpu=v7 -Os -std=gnu11 -D_REENTRANT -D__EXTENSIONS__ -Wno-implicit-int -nostdinc -isystem "$($cc -print-file-name=include)")
for sdk in 251 7;do
  flags=(-isystem "$u/include")
  if [[ $sdk == 7 ]];then flags=(-DSOL7 -isystem /opt/sysroot-build/usr/include);fi
  "$cc" "${opts[@]}" "${flags[@]}" -c abi.c -o "abi$sdk.o"
  sparc-sun-solaris2.7-objcopy -O binary -j .staticlock "abi$sdk.o" "init$sdk.bin"
done
test "$(wc -c <init251.bin)" -eq 24
cmp init251.bin init7.bin
cmp init251.bin <(head -c 24 /dev/zero)
echo 'static initializers both 24 zero bytes, alignment 8, offsets 0 8 16'
for c in mutex test; do
  "$cc" "${opts[@]}" -isystem "$u/include" -fPIC -Werror=incompatible-pointer-types -c "$c.c" -o "$c.o"
done
link=(-mcpu=v7 -nostdlib -L"$u/lib" -Wl,-rpath-link,"$u/lib" -Wl,-z,defs)
flags=()
for fn in attr_settype attr_gettype attr_destroy _init _destroy _lock _trylock _unlock; do
 flags+=("-Wl,--wrap=pthread_mutex$fn")
done
printf '%s\n' "${flags[@]}" >wrap.flags
"$cc" "${link[@]}" "$($cc -print-file-name=crt1.o)" "$($cc -print-file-name=crti.o)" test.o mutex.o "$($cc -print-file-name=crtn.o)" "${flags[@]}" -lthread -lc -lgcc -o test-mutex251
sparc-sun-solaris2.7-readelf -d test-mutex251|grep NEEDED
sparc-sun-solaris2.7-readelf -V test-mutex251
sparc-sun-solaris2.7-nm -D test-mutex251 |grep mutex
# Rebuild the same caller using the actual Solaris 7 declarations.
"$cc" "${opts[@]}" -isystem /opt/sysroot-build/usr/include -fPIC -Werror=implicit-function-declaration -c test.c -o test7.o
"$cc" "${link[@]}" "$($cc -print-file-name=crt1.o)" "$($cc -print-file-name=crti.o)" test7.o mutex.o "$($cc -print-file-name=crtn.o)" "${flags[@]}" -lthread -lc -lgcc -o test-mutex7
if cmp -s test-mutex251 test-mutex7; then echo 'Both test executables byte-identical';else echo 'Inspect test ABI differences';fi
