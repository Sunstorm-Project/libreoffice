#!/bin/bash
# Run in a private directory with desktop251.py and both locale helpers.
set -euo pipefail
python3 locale-tables251.py
w=/tmp/check/workdir
cc=sparc-sun-solaris2.7-gcc
crt() { "$cc" -print-file-name="$1.o"; }
o=/tmp/desktop251-local/lib
u=/tmp/lo-sdk251/usr
flags=(-mcpu=v7 -mtune=cypress -Os -std=c++20 -fPIC -fvisibility=hidden
 -fvisibility-inlines-hidden -DNDEBUG -DOSL_DEBUG_LEVEL=0 -DCPPU_ENV=gcc3
 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64
 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY
 -D_GLIBCXX_HAS_GTHREADS -I/src/include -I/src/i18npool/inc -I/tmp/check/config_host
 -I"$w/UnoApiHeadersTarget/udkapi/normal" -I"$w/UnoApiHeadersTarget/offapi/normal"
 -I"$w/UnpackedTarball/boost" -isystem /opt/sysroot-build/opt/sst/include)
mkdir tables
for group in $(python3 -c 'import runpy; print(*runpy.run_path("locale-tables251.py")["groups"])'); do
    name=libsst$group.so
    sparc-sun-solaris2.7-g++ "${flags[@]}" -c "$group.cxx" -o "$group.o"
    "$cc" -mcpu=v7 -nostdlib -L"$u/lib" -Wl,--eh-frame-hdr,-rpath-link,"$u/lib:$o" \
        -shared -Wl,-soname,"$name",-z,defs,-z,text,--version-script="$group.map" \
        "$(crt crti)" "$(crt crtbeginS)" "$group.o" "@$group.list" \
        -Wl,--as-needed "$o/libstdc++.so.6" -lc -lgcc_eh -lgcc \
        "$(crt crtendS)" "$(crt crtn)" -o "tables/$name"
    sparc-sun-solaris2.7-strip --strip-unneeded "tables/$name"
done
sparc-sun-solaris2.7-g++ "${flags[@]}" -c dispatch.cxx -o dispatch.o
SST251_LOCAL_CALLS=1 STRICT=1 python3 - <<'PY'
from pathlib import Path
import subprocess
w=Path.cwd()
import desktop251 as d
name='libi18npoollo.so'
d.logs=w
d.liblists[name]=w/'pool.list'
if d.link(name,w/'tables'):
    raise RuntimeError((w/name).read_text()[-1500:])
subprocess.run(['sparc-sun-solaris2.7-strip','--strip-unneeded',w/'tables'/name],check=True)
PY
