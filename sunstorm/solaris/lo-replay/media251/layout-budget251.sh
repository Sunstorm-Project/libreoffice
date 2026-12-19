#!/bin/bash
# Apply the production cache transformations to an isolated source mirror.
set -euo pipefail
base=$1
[[ $base == /* ]]
python3 - <<'PYTHON'
from pathlib import Path
import runpy
b = runpy.run_path('cache-budget.py')
f = runpy.run_path('font-demand.py')
for name in [b[k] for k in ('lru','glyph_header','glyphs','runs','schema','fonts')] + [f['fonts']]:
    p = Path(name)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((Path('/src')/p).read_bytes())
b['adapt'](Path.cwd())
f['adapt'](Path.cwd())
PYTHON
args=()
for lib in $(cat /tmp/desktop251-local/stock251/members); do
    args+=(-o "/tmp/check/workdir/Headers/Library/$lib")
done
for f in /tmp/check/workdir/ExternalProject/* /src/external/*; do
    args+=(-o "/tmp/check/workdir/ExternalProject/${f##*/}/build")
done
bash /out/make.sh -n verbose=t "${args[@]}" -W /src/vcl/source/gdi/impglyphitem.cxx \
    -W /src/vcl/source/text/TextLayoutCache.cxx Library_vcl >commands 2>make.log
python3 - "$base" <<'PY'
from pathlib import Path
import shlex
import subprocess
import sys

out, base = Path.cwd(), Path(sys.argv[1])
commands = (out/'commands').read_text().splitlines()
items = (base/'inputs').read_text().split()
layout = (base/'order.ld').read_text()
for unit in ('vcl/source/gdi/impglyphitem', 'vcl/source/text/TextLayoutCache'):
    name = Path(unit).name
    src = unit+'.cxx'
    line, = [line for line in commands if ' -c $S/'+src+' ' in line]
    cmd = line[line.index('sparc-sun-solaris2.7-g++ '):]
    for key, value in (('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                       ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')):
        cmd = cmd.replace(key, value)
    args = shlex.split(cmd)
    if (args[args.index('-o')+1] != '/tmp/check/workdir/CxxObject/'+unit+'.o'
            or '-fPIC' not in args or set(args) & {'&&','-MF','-MD','-MMD'}):
        raise ValueError(unit)
    obj = str(out/(name+'.o'))
    args[args.index('-o')+1] = obj
    args[args.index('/src/'+src)] = str(out/src)
    args.insert(1, '-I'+str(out/'include'))
    args.append('-I'+str(Path('/src',unit).parent))
    subprocess.run(args + ['-Os','-ffunction-sections'], cwd='/src', check=True)
    old, = [item for item in items if item.endswith('/'+unit+'.o')]
    items[items.index(old)] = obj
    layout = layout.replace(old+'(',obj+'(')
(out/'inputs').write_text('\n'.join(items)+'\n')
(out/'order.ld').write_text(layout)
for suffix in ('list','order'):
    name = 'libsclo.so.'+suffix
    (out/name).write_bytes((base/name).read_bytes())
PY
