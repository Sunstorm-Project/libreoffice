#!/bin/bash
set -eu
cd /tmp/check
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
m=/out/media251
o=$m/combined
crt() { "$cc" -print-file-name="$1.o"; }
link=(-mcpu=v7 -nostdlib -L"$u/lib" -Wl,--eh-frame-hdr,-rpath-link,"$u/lib:$o" $(cat "$m/mutex/wrap.flags") -Wl,--wrap=sem_trywait)
deps=("$o/libstdc++.so.6" "$o/libsolcompat.so.1" -lposix4 -lpthread -lthread -ldl -lnsl -lsocket -lm -lc -lw -lgcc_eh -lgcc)
$cc -mcpu=v7 -Os -fPIC -std=gnu11 -D_REENTRANT -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$u/include" -c "$m/native/osl251.c" -o /tmp/lo-sdk251/osl251.o
sed 's@/tmp/check/workdir/CxxObject/sal/osl/unx/random.o@/tmp/lo-sdk251/osl251.o@g' workdir/LinkTarget/Library/libuno_sal.so.3.objectlist >/tmp/lo-sdk251/sal.objects
grep -q osl251.o /tmp/lo-sdk251/sal.objects
$cc "${link[@]}" -Wl,--wrap=dlsym -shared -Wl,-soname,libuno_sal.so.3,-z,defs,-z,text,--version-script=/src/sal/util/sal.map "$(crt crti)" "$(crt crtbeginS)" @/tmp/lo-sdk251/sal.objects workdir/LinkTarget/StaticLibrary/libzlib.a "${deps[@]}" "$(crt crtendS)" "$(crt crtn)" -o "$o/libuno_sal.so.3"
$cc -mcpu=v7 -Os -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -I/src/include -Iconfig_host -c "$m/native/saltest.c" -o /tmp/lo-sdk251/saltest.o
$cc "${link[@]}" "$(crt crt1)" "$(crt crti)" "$(crt crtbegin)" /tmp/lo-sdk251/saltest.o "$o/libuno_sal.so.3" "${deps[@]}" "$(crt crtend)" "$(crt crtn)" -o "$o/saltest"
