#!/bin/bash
# Diagnostic link for callers built against Solaris 7 large-file declarations.
set -eu
o=/out/media251
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
d=$(mktemp -d /tmp/compat251.XXXXXX)
echo "$d"
cd "$d"
tar xf "$o/compat-source.tar"
cat >test.mk <<'END'
include Makefile
objects: $(filter-out src/locale.lo src/ctype_compat.lo src/multibyte.lo,$(PIC_OBJS))
END
python3 "$o/native/prepare.py"
$cc -mcpu=v7 -std=gnu11 -D_REENTRANT -D_POSIX_PTHREAD_SEMANTICS -D__EXTENSIONS__ -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$u/include" -Os -fPIC -c "$o/native/profile.c" -o profile.o
$cc -mcpu=v7 -std=gnu11 -D_REENTRANT -D_POSIX_PTHREAD_SEMANTICS -D__EXTENSIONS__ -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$u/include" -Os -fPIC -c "$o/native/aux251.c" -o aux251.o
make -f test.mk -j4 -k CC="$cc" CFLAGS="-mcpu=v7 -Os -std=gnu11 -D__EXTENSIONS__ -Wno-implicit-int" objects >compile.log 2>&1 || { grep 'error:' compile.log|head -15;exit 1; }
$cc -nostdlib -mcpu=v7 -shared $(cat "$o/mutex/wrap.flags") -Wl,-soname,libsolcompat.so.1,--wrap=sem_trywait,-z,defs -L"$u/lib" -Wl,-rpath-link,"$u/lib" -o libsolcompat.so.1 "$($cc -print-file-name=crti.o)" "$($cc -print-file-name=crtbeginS.o)" aux251.o $(find src -name '*.lo'|sort) /tmp/lo-sdk251/{sem,ipv4}.o profile.o "$o"/{files/native,files/large,locks/rw251,chars/chars,mutex/mutex}.o -lposix4 -lpthread -lthread -lsocket -lnsl -ldl -lm -lw -lgcc -lc -lgcc "$($cc -print-file-name=crtendS.o)" "$($cc -print-file-name=crtn.o)" >link.log 2>&1 || { grep 'undefined reference' link.log|cut -d\` -f2|sort -u; tail -3 link.log;exit 1; }
sparc-sun-solaris2.7-readelf -d libsolcompat.so.1 |grep NEEDED
if sparc-sun-solaris2.7-readelf -d libsolcompat.so.1 |grep TEXTREL; then exit 1;fi
cp libsolcompat.so.1 "$o/native/"
