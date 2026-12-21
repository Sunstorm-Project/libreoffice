#!/bin/bash
set -eu
cc=sparc-sun-solaris2.7-gcc
u=/tmp/lo-sdk251/usr
src=$(realpath "$(dirname "$0")/check-string-capacity251.c")
dir=$(realpath "${1:?staged library directory}")
dest=$(realpath -m "${2:?private output path}")
cd /tmp/check
crt() { "$cc" -print-file-name="$1.o"; }
"$cc" -mcpu=v7 -Os -std=gnu11 -Wall -Werror -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 \
    -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS \
    -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -I/src/include -Iconfig_host \
    -nostdlib -L"$u/lib" -Wl,--eh-frame-hdr,-z,defs,-z,text,-rpath-link,"$u/lib:$dir:/tmp/desktop251-local/lib" \
    "$(crt crt1)" "$(crt crti)" "$(crt crtbegin)" "$src" "$dir/libuno_sal.so.3" \
    /tmp/desktop251-local/lib/libsolcompat.so.1 -lc -lgcc "$(crt crtend)" "$(crt crtn)" -o "$dest"
sparc-sun-solaris2.7-readelf -d "$dest" | grep NEEDED
