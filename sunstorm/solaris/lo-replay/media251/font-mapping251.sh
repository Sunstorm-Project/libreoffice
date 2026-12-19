#!/bin/bash
# Private combined replay. The font file allocator and its users must see
# the same class declarations. Never replace installed headers in place.
set -euo pipefail
base=$1
[[ $base == /* ]]
python3 font-mapping251.py /src "$PWD"
python3 layout-storage251.py /src
folder=vcl/unx/generic/glyphs
args=()
for lib in $(cat /tmp/desktop251-local/stock251/members); do
    args+=(-o "/tmp/check/workdir/Headers/Library/$lib")
done
for f in /tmp/check/workdir/ExternalProject/* /src/external/*; do
    args+=(-o "/tmp/check/workdir/ExternalProject/${f##*/}/build")
done
bash /out/make.sh -n verbose=t "${args[@]}" -W /src/$folder/freetype_glyphcache.cxx \
    -W /src/$folder/glyphcache.cxx -W /src/vcl/source/gdi/CommonSalLayout.cxx Library_vcl >commands 2>make.log
python3 - "$base" <<'PY'
from pathlib import Path
import shlex
import subprocess
import sys

out, base = Path.cwd(), Path(sys.argv[1])
commands = (out/'commands').read_text().splitlines()
items = (base/'inputs').read_text().split()
layout = (base/'order.ld').read_text()
for name in ('freetype_glyphcache', 'glyphcache', 'CommonSalLayout'):
    unit = ('vcl/source/gdi/' if name=='CommonSalLayout' else 'vcl/unx/generic/glyphs/')+name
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
    if name!='glyphcache':
        args[args.index('/src/'+src)] = str(out/(name+'.cxx'))
    args.insert(1, '-I'+str(out))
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
