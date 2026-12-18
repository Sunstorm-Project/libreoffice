set -eu
cd /out/media251/ximage
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
flags="-mcpu=v7 -Os -std=gnu11 -Wno-implicit-int -Werror=implicit-function-declaration -D_REENTRANT -fPIC"
printf '#include "abi.h"\n#include <X11/Xlibint.h>\n' | $cc $flags -I/opt/sysroot-build/usr/openwin/include -x c -fsyntax-only -
$cc $flags -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$u/include" -isystem "$u/openwin/share/include" -c ximage.c xtest.c
link="-L$u/lib -L$u/openwin/lib -Wl,-rpath-link,$u/lib:$u/openwin/lib"
$cc -mcpu=v7 -shared -nostdlib -Wl,-z,defs,-soname,libx251.so -o libx251.so ximage.o $link -lX11 -lc -lgcc
$cc -mcpu=v7 -nostdlib "$($cc -print-file-name=crt1.o)" "$($cc -print-file-name=crti.o)" xtest.o "$($cc -print-file-name=crtn.o)" $link ./libx251.so -lX11 -lc -lgcc -o ximage-test
sparc-sun-solaris2.7-readelf -d libx251.so ximage-test|grep NEEDED
sparc-sun-solaris2.7-nm -D libx251.so
