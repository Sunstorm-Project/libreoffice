#!/bin/bash
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
mode=$1
out=$2
base=$3
[[ $out == /* && $base == /* ]]
cd /tmp/check
u=/tmp/lo-sdk251/usr
o=/tmp/desktop251-local/lib
if [[ $mode == prepare ]]; then
python3 "$m/signature-provider251.py" /src/svl/source/crypto/cryptosign.cxx "$out"
for unit in dispatch sign; do
w=/tmp/check/workdir
t=$w/UnpackedTarball
sparc-sun-solaris2.7-g++ -mcpu=v7 -mtune=cypress -Os -std=c++20 -fPIC \
 -fvisibility=hidden -fvisibility-inlines-hidden -fno-strict-aliasing \
 -DNDEBUG -DOPTIMIZE -DOSL_DEBUG_LEVEL=0 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 \
 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS \
 -D_PTHREADS -D_REENTRANT -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY \
 -D_GLIBCXX_HAS_GTHREADS -DSVL_DLLIMPLEMENTATION -I/src/include -I"$w/CustomTarget/officecfg/registry" -I/tmp/check/config_host \
 -I"$w/UnoApiHeadersTarget/udkapi/normal" -I"$w/UnoApiHeadersTarget/offapi/normal" \
 -I"$t/boost" -I"$t/nss/dist/public/nss" -I"$t/nss/dist/out/include" -I"$t/curl/include" -isystem /opt/sysroot-build/opt/sst/include \
 -c "$out/$unit.cxx" -o "$out/$unit.o"
done
python3 - "$out" "$base" <<'PY'
from pathlib import Path
import sys
out, base = map(Path, sys.argv[1:])
items = (base/'inputs').read_text().splitlines()
obj, = [i for i in items if i.endswith('/svl/source/crypto/cryptosign.o')]
items[items.index(obj)] = str(out/'dispatch.o')
for dep in ('libsmime3.so', 'libplc4.so', 'libcurl.so.4'):
    name, = [i for i in items if Path(i).name == dep]
    items.remove(name)
(out/'inputs').write_text('\n'.join(items)+'\n')
(out/'order.ld').write_text(''.join(line for line in
    (base/'order.ld').read_text().splitlines(True) if obj+'(' not in line))
PY
elif [[ $mode == link ]]; then
    cc=sparc-sun-solaris2.7-gcc
    crt() { "$cc" -print-file-name="$1.o"; }
    "$cc" -mcpu=v7 -nostdlib -L"$u/lib" -Wl,--eh-frame-hdr,-rpath-link,"$u/lib:$o:$base" \
      -shared -Wl,-soname,libsstsign.so,-z,defs,-z,text "$(crt crti)" "$(crt crtbeginS)" \
      "$out/sign.o" "$base/libsofficeapp.so" "$o"/{libsmime3.so,libnss3.so,libplc4.so,libnspr4.so,libcurl.so.4} \
      "$o"/{libuno_cppu.so.3,libuno_sal.so.3,libstdc++.so.6,libsolcompat.so.1} \
      -lposix4 -lpthread -lthread -ldl -lnsl -lsocket -lm -lc -lw -lgcc_eh -lgcc \
      "$(crt crtendS)" "$(crt crtn)" -o "$out/libsstsign.so"
    sparc-sun-solaris2.7-strip --strip-unneeded "$out/libsstsign.so"
else
    exit 2
fi
