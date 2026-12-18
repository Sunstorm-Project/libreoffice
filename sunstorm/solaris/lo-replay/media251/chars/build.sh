set -eu
cd /out/media251/chars
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
flags="-mcpu=v7 -Os -std=gnu11 -D__EXTENSIONS__ -D_REENTRANT -fPIC -fno-builtin -Werror=implicit-function-declaration"
python3 gen.py
$cc $flags -c chars.c
$cc $flags -c chartest.c
$cc -mcpu=v7 -nostdlib "$($cc -print-file-name=crt1.o)" "$($cc -print-file-name=crti.o)" chartest.o chars.o "$($cc -print-file-name=crtn.o)" -L"$u/lib" -Wl,-rpath-link,"$u/lib" -lc -lgcc -o chartest
sparc-sun-solaris2.7-readelf -d chartest |grep NEEDED
sparc-sun-solaris2.7-nm -g chars.o
