#!/bin/bash
# Recompile all three modules' selected objects without changing optimization.
set -euo pipefail
cd "$1"
cat libswlo.so.hot libsclo.so.hot libsdlo.so.hot >hot
args=()
while read -r unit; do args+=(-W "/src/$unit.cxx"); done <hot
for lib in $(cat /tmp/desktop251-local/stock251/members) libswlo.so libsclo.so libsdlo.so; do
    args+=(-o "/tmp/check/workdir/Headers/Library/$lib")
done
for f in /tmp/check/workdir/ExternalProject/* /src/external/*; do
    args+=(-o "/tmp/check/workdir/ExternalProject/${f##*/}/build")
done
bash /out/make.sh -n verbose=t "${args[@]}" Library_sw Library_sc Library_sd >commands 2>make.log
python3 - <<'PY'
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import shlex
import subprocess

units = Path('hot').read_text().split()
if len(set(units)) != len(units):
    raise ValueError('duplicate units')
lines = Path('commands').read_text().splitlines()
jobs = []
for unit in units:
    src = unit+'.cxx'
    matches = [l for l in lines if ' -c $S/'+src+' ' in l]
    if len(matches) != 1:
        raise ValueError((src, len(matches)))
    line = matches[0]
    cmd = line[line.index('sparc-sun-solaris2.7-g++ '):]
    for key, value in (('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                       ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')):
        cmd = cmd.replace(key, value)
    args = shlex.split(cmd)
    i = args.index('-o')+1
    old = Path('/tmp/check/workdir/CxxObject')/(unit+'.o')
    if args[i] != str(old) or '-fPIC' not in args or set(args) & {'&&','-MD','-MMD','-MF'}:
        raise ValueError(unit)
    new = Path.cwd()/'split'/(unit+'.o')
    new.parent.mkdir(parents=True, exist_ok=True)
    args[i] = str(new)
    jobs.append((old, new, args+['-ffunction-sections']))

def compile_unit(job):
    old, new, cmd = job
    with new.with_suffix('.log').open('w') as f:
        subprocess.run(cmd, cwd='/src', stdout=f, stderr=f, check=True)
    print(new, flush=True)

with ThreadPoolExecutor(3) as pool:
    list(pool.map(compile_unit, jobs))
Path('changes.tsv').write_text(''.join(f'{old}\t{new}\n' for old,new,_ in jobs))
PY
