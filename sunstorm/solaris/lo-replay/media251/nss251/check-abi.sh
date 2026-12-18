#!/bin/bash
set -eu
cd /out/media251/nss251
cc=sparc-sun-solaris2.7-gcc
for sdk in /tmp/lo-sdk251/usr /opt/sysroot-build/usr; do
"$cc" -mcpu=v7 -nostdinc -isystem "$($cc -print-file-name=include)" -isystem "$sdk/include" -D__EXTENSIONS__ -D_REENTRANT -x c -c -o check.o - <<'END'
#include <stddef.h>
#include <sys/types.h>
#include <sys/stat.h>
#include <fcntl.h>
#define ST(f) offsetof(struct stat,f)
#define FL(f) offsetof(struct flock,f)
const int a[] __attribute__((section(".info251")))={sizeof(off_t),sizeof(struct stat),ST(st_size),ST(st_dev),ST(st_mode),ST(st_nlink),ST(st_ino),ST(st_uid),ST(st_gid),sizeof(struct flock),FL(l_start),FL(l_len),FL(l_pid),FL(l_whence),FL(l_type),F_SETLK,F_SETLKW,F_GETLK};
END
sparc-sun-solaris2.7-objcopy -O binary -j .info251 check.o "$(basename "$(dirname "$sdk")").bin"
done
cmp lo-sdk251.bin sysroot-build.bin
