#!/bin/bash
set -eu
cd /out/media251/nss251
cc=sparc-sun-solaris2.7-gcc
"$cc" -mcpu=v7 -DSQLITE_DISABLE_LFS -DSQLITE_THREADSAFE=1 -DSOLARIS -DSVR4 -DSYSV -D__EXTENSIONS__ -D_REENTRANT -D_POSIX_PTHREAD_SEMANTICS -fPIC -DNDEBUG -Os -std=gnu99 -Werror=implicit-function-declaration -Wno-implicit-int -c /tmp/check/workdir/UnpackedTarball/nss/nss/lib/sqlite/sqlite3.c -o sqlite251.o
