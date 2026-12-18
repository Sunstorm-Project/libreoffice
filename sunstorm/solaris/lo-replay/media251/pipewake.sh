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
d=/tmp/lo-sdk251/pipewake
mkdir -p "$d" "$m/pipewake"
for unit in pipe socket; do
 sparc-sun-solaris2.7-g++ -mcpu=v7 -Os -fPIC -std=c++20 -fvisibility=hidden -fvisibility-inlines-hidden -DNDEBUG -DOSL_DEBUG_LEVEL=0 -DLIBO_INTERNAL_ONLY -DSAL_DLLIMPLEMENTATION -DCLOSESOCKET_DOESNT_WAKE_UP_ACCEPT=1 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -I/src/include -I/src/sal/inc -Iconfig_host -c "/src/sal/osl/unx/$unit.cxx" -o "$d/$unit.o"
done
sed "s|/tmp/check/workdir/CxxObject/sal/osl/unx/pipe.o|$d/pipe.o|;s|/tmp/check/workdir/CxxObject/sal/osl/unx/socket.o|$d/socket.o|" /tmp/lo-sdk251/sal.objects >"$d/list"
grep -q "$d/pipe.o" "$d/list"
grep -q "$d/socket.o" "$d/list"
$cc "${link[@]}" -Wl,--wrap=dlsym -shared -Wl,-soname,libuno_sal.so.3,-z,defs,-z,text,--version-script=/src/sal/util/sal.map "$(crt crti)" "$(crt crtbeginS)" @"$d/list" workdir/LinkTarget/StaticLibrary/libzlib.a "${deps[@]}" "$(crt crtendS)" "$(crt crtn)" -o "$m/pipewake/libuno_sal.so.3"
$cc -mcpu=v7 -Os -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -I/src/include -Iconfig_host -c "$m/pipecheck.c" -o $d/pipecheck.o
$cc "${link[@]}" "$(crt crt1)" "$(crt crti)" "$(crt crtbegin)" $d/pipecheck.o "$o/libuno_sal.so.3" "${deps[@]}" "$(crt crtend)" "$(crt crtn)" -o "$m/pipecheck"
