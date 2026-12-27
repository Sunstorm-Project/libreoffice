#!/bin/bash
# Build the pool and optional locale service provider from the table replay.
set -euo pipefail
base=$1
[[ $base == /* ]]
python3 locale-services251.py "$base"
args=()
for lib in $(cat /tmp/desktop251-local/stock251/members); do
    args+=(-o "/tmp/check/workdir/Headers/Library/$lib")
done
for f in /tmp/check/workdir/ExternalProject/* /src/external/*; do
    args+=(-o "/tmp/check/workdir/ExternalProject/${f##*/}/build")
done
bash /out/make.sh -n verbose=t "${args[@]}" -W /src/i18npool/source/registerservices/registerservices.cxx Library_i18npool >commands 2>make.log
python3 - "$base" <<'PY'
from pathlib import Path
import shlex
import subprocess
import sys

out, base = Path.cwd(), Path(sys.argv[1])
commands = (out/'commands').read_text().splitlines()
for name in ('main','impl'):
    unit = 'i18npool/source/registerservices/registerservices'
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
    args[args.index('/src/'+src)] = str(out/(name+'.cxx'))
    args.insert(1, '-I'+str(out/'include'))
    args.append('-I'+str(Path('/src',unit).parent))
    subprocess.run(args + ['-Os','-ffunction-sections'], cwd='/src', check=True)
import os, runpy
os.environ.update(SST251_LOCAL_CALLS='1',STRICT='1')
spec=runpy.run_path('locale-services251.py')
import desktop251 as d
d.logs=out
pool=spec['pool']
replay = None
if 'SST251_PRIVATE_OUTPUT' in os.environ:
    replay = runpy.run_path(str(out/'private-unwind251.py'))['build']
for label,output in [('main',pool),('impl',spec['provider'])]:
    d.liblists[pool]=out/(label+'.list')
    folder=out/label
    if d.link(pool, folder, soname=output, replay=replay if label=='impl' else None,
              omit={'libicui18n.so.78'} if label=='main' else set()):
        raise RuntimeError((out/pool).read_text()[-1600:])
    (out/'linked').mkdir(exist_ok=True)
    (folder/pool).replace(out/'linked'/output)
    subprocess.run(['sparc-sun-solaris2.7-strip','--strip-unneeded',out/'linked'/output],check=True)
PY
