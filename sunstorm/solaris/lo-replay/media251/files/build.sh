set -eu
cd /out/media251/files
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
flags="-mcpu=v7 -Os -std=gnu11 -Wno-implicit-int -Werror=implicit-function-declaration -D_REENTRANT -fPIC"
$cc $flags -fvisibility=hidden -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$u/include" -c native.c
$cc $flags -D_LARGEFILE64_SOURCE -c large.c
$cc -mcpu=v7 -shared -nostdlib -Wl,-z,defs,-soname,file251.so -o file251.so native.o large.o -L"$u/lib" -Wl,-rpath-link,"$u/lib" -lpthread -lthread -lc -lgcc
$cc $flags -D_LARGEFILE64_SOURCE -c filetest.c
$cc -mcpu=v7 -nostdlib "$($cc -print-file-name=crt1.o)" "$($cc -print-file-name=crti.o)" filetest.o "$($cc -print-file-name=crtn.o)" -L"$u/lib" -Wl,-rpath-link,"$u/lib" ./file251.so -lpthread -lthread -lc -lgcc -o filetest
sparc-sun-solaris2.7-readelf -d file251.so filetest |grep NEEDED
