set -eu
cd /tmp/lo-sdk251
cc=sparc-sun-solaris2.7-gcc
u=$PWD/usr
o=/out/media251/native
for src in ipv4 check sem; do
 $cc -mcpu=v7 -Os -std=gnu11 -fPIC -D_REENTRANT -D__EXTENSIONS__ -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$u/include" -c "$o/$src.c" -o "$src.o"
done
$cc -mcpu=v7 -nostdlib "$($cc -print-file-name=crt1.o)" "$($cc -print-file-name=crti.o)" check.o ipv4.o sem.o -Wl,--wrap=sem_trywait "$($cc -print-file-name=crtn.o)" -L"$u/lib" -Wl,-rpath-link,"$u/lib" -lposix4 -lthread -lc -lgcc -o "$o/check"
sparc-sun-solaris2.7-readelf -d "$o/check" |grep NEEDED
