#!/bin/bash
set -euo pipefail
m=$(cd "$(dirname "$0")" && pwd)
out=${1:?fresh absolute output directory}
[[ $out == /* ]]
mkdir "$out"
python3 "$m/math-providers251.py" /src "$out"
w=/tmp/check/workdir
t=$w/UnpackedTarball
flags=(-mcpu=v7 -mtune=cypress -Os -std=c++20 -fPIC -fvisibility=hidden
 -fvisibility-inlines-hidden -fno-strict-aliasing -DNDEBUG -DOPTIMIZE -DOSL_DEBUG_LEVEL=0
 -DCPPU_ENV=gcc3 -DSPARC -DSST_SOLARIS7 -DSUN -DSUN4 -DSYSV -DUNIX -DUNX
 -D_FILE_OFFSET_BITS=64 -D_POSIX_PTHREAD_SEMANTICS -D_PTHREADS -D_REENTRANT
 -D__EXTENSIONS__ -DLIBO_INTERNAL_ONLY -D_GLIBCXX_HAS_GTHREADS -DSM_DLLIMPLEMENTATION
 -I"$out" -I/src/starmath/inc -I/src/starmath/inc/mathml -I/src/starmath/source
 -I"$w/SdiTarget/starmath/sdi" -I/src/include -I/tmp/check/config_host
 -I"$w/UnoApiHeadersTarget/udkapi/normal" -I"$w/UnoApiHeadersTarget/offapi/normal"
 -I"$w/CustomTarget/officecfg/registry" -I"$w/CustomTarget/oox/generated"
 -I"$t/boost" -I"$t/icu/source/common" -I"$t/icu/source/i18n" -I"$t/libxml2/include"
 -I"$t/frozen/include" -isystem /opt/sysroot-build/opt/sst/include)
jobs=()
for unit in unomodel document rtfexport ooxmlimport; do
    source="$out/$unit.cxx"
    sparc-sun-solaris2.7-g++ "${flags[@]}" -c "$source" -o "$out/$unit.o" &
    jobs+=("$!")
done
sparc-sun-solaris2.7-g++ -I/src/oox/inc "${flags[@]}" -USM_DLLIMPLEMENTATION -DOOX_DLLIMPLEMENTATION \
    -I"$w/UnoApiHeadersTarget/oovbaapi/normal" -c "$out/imexport.cxx" -o "$out/imexport.o" &
jobs+=("$!")
failed=0
for job in "${jobs[@]}"; do wait "$job" || failed=1; done
if ((failed)); then exit 1; fi
PYTHONPATH="$m" SST251_LOCAL_CALLS=1 STRICT=1 python3 - "$out" <<'PY'
from pathlib import Path
import re
import subprocess as sp
import sys
import desktop251 as d

out = Path(sys.argv[1])
oox = 'libooxlo.so'
parts = d.liblists[oox].read_text().split()
index, = [i for i, part in enumerate(parts) if part.endswith('/oox/source/mathml/imexport.o')]
parts[index] = str(out/'imexport.o')
d.liblists[oox] = out/'oox.list'
d.liblists[oox].write_text(' '.join(parts)+'\n')
d.logs = out/'logs'
d.logs.mkdir()
# OOXML uses comphelper for encryption. Keep the underlying NSS stack
# off the ordinary format path and let -z defs catch any new direct use.
if d.link(oox, out, omit={'libsmime3.so', 'libplc4.so', 'libnspr4.so', 'libnss3.so'}):
    raise RuntimeError((d.logs/oox).read_text()[-1000:])
sp.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded', out/oox], check=True)
name = 'libsmlo.so'
objects = d.liblists[name].read_text().split()
for unit in ('unomodel', 'document', 'rtfexport', 'ooxmlimport'):
    i, = [i for i,p in enumerate(objects) if p.endswith('/starmath/source/'+unit+'.o')]
    if unit == 'ooxmlimport':
        del objects[i]
    else:
        objects[i] = str(out/(unit+'.o'))
info = sp.check_output(['readelf', '-d', d.old/name], text=True)
needed = re.findall(r'\(NEEDED\).*?\[(.*?)\]', info)
skip = {'libgcc_s.so.1', 'libstdc++.so.6', 'libsolcompat.so.1', 'libmsfilterlo.so', 'libooxlo.so'}
libs = [d.o/n for n in needed if n not in skip and (d.o/n).is_file()]
provider = 'libsstmathread.so'
script = out/'provider.map'
script.write_text('{ global: sst_math_read_v1; local: *; };\n')
for soname, inputs in [(name, [*objects, *libs]),
                       (provider, ['-Wl,--version-script='+str(script), out/'ooxmlimport.o',
                                   out/oox, d.o/'libuno_sal.so.3'])]:
    target = out/soname
    sp.run([*d.flags, '-shared', '-Wl,-Bsymbolic-functions,-soname,'+soname,
            *d.start, *inputs, '-Wl,--start-group', *d.archives, '-Wl,--end-group',
            *d.deps, *d.end, '-o', target], check=True)
    sp.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded', target], check=True)
    print(soname, target.stat().st_size)
PY
