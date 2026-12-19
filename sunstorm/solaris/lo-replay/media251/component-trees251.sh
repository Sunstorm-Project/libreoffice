#!/bin/bash
# Reuse the exact branch build and replace only deferred-tree consumers.
set -euo pipefail
recipes=$(cd "$(dirname "$0")" && pwd)
base=/tmp/branches251
from=/tmp/desktop251-local/keys-demand
out=$(mktemp -d /tmp/trees251.XXXXXXXX)
echo "$out"
cp "$base"/*.hxx "$base/components.cxx" "$from"/{data,xcsparser}.cxx "$out/"
python3 "$recipes/component-trees251.py" generate "$out"
for unit in components data xcsparser; do
    bash "$from/compile" "$out/$unit.o"
done
cd /out/media251
export SST251_LOCAL_CALLS=1 STRICT=1 PYTHONPATH=/out/media251
python3 - "$out" "$base" "$recipes" <<'PY'
import desktop251 as d
from pathlib import Path
import runpy
import subprocess
import sys

out, base, scripts = map(Path, sys.argv[1:])
contract = runpy.run_path(str(scripts/'module-private251.py'))['contract']
name = 'libconfigmgrlo.so'
objects = (base/'objects.list').read_text().split()
for unit in ('components', 'data', 'xcsparser'):
    i, = [j for j, obj in enumerate(objects) if Path(obj).name == unit+'.o']
    objects[i] = str(out/(unit+'.o'))
(out/'objects.list').write_text(' '.join(objects)+'\n')
d.logs = out
for mode, root in [('control',base), ('candidate',out)]:
    d.liblists[name] = root/'objects.list'
    dest = out/mode
    if d.link(name,dest):
        raise RuntimeError((out/name).read_text()[-1200:])
    subprocess.run(['sparc-sun-solaris2.7-strip','--strip-unneeded',dest/name],check=True)
    if mode == 'control' and (dest/name).read_bytes() != (base/name).read_bytes():
        raise ValueError('unmatched control')
    if contract(dest/name) != contract(base/name):
        raise ValueError('changed configuration ABI')
    print(mode, (dest/name).stat().st_size)
PY
