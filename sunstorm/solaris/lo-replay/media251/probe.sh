set -eu
cd /tmp/lo-sdk251
cc=sparc-sun-solaris2.7-gcc
u=$PWD/usr
out=/out/media251
$cc -mcpu=v7 -Os -std=gnu11 -Wno-implicit-int -D_REENTRANT -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$u/include" -isystem "$u/openwin/share/include" -c "$out/probe.c" -o probe.o
$cc -mcpu=v7 -nostdlib "$($cc -print-file-name=crt1.o)" "$($cc -print-file-name=crti.o)" probe.o "$($cc -print-file-name=crtn.o)" -L"$u/lib" -L"$u/openwin/lib" -Wl,-rpath-link,"$u/lib:$u/openwin/lib" -lX11 -lthread -lc -lgcc -o "$out/probe"
sparc-sun-solaris2.7-readelf -d "$out/probe" |grep NEEDED
