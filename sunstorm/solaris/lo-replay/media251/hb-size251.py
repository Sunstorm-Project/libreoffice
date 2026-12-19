"""Rebuild the private shaping archive with -Os last, preserving Meson inputs."""
import argparse
import concurrent.futures
import json
from pathlib import Path
import shlex
import subprocess as sp
import tempfile

base=Path('/tmp/check/workdir/UnpackedTarball/harfbuzz/builddir')
parser=argparse.ArgumentParser()
parser.add_argument('--subset',action='store_true')
parser.add_argument('--function-sections', action='store_true')
options=parser.parse_args()
archive=base/'src'/('libharfbuzz-subset.a' if options.subset else 'libharfbuzz.a')
out=Path(tempfile.mkdtemp(prefix='hb-size251.'))
print(out,flush=True)
ar='sparc-sun-solaris2.7-ar'
members=sp.check_output([ar,'t',archive],text=True).splitlines()
jobs={}
for row in json.loads((base/'compile_commands.json').read_text()):
    obj=Path(row['output'])
    if obj.parent!=Path('src')/(archive.name+'.p'):
        continue
    args=shlex.split(row['command'])
    if (args[0]!='sparc-sun-solaris2.7-g++' or Path(row['directory'])!=base
            or '-fPIC' not in args or '-mcpu=v7' not in args or obj.name in jobs):
        raise ValueError(obj)
    for flag,old,suffix in (('-o',str(obj),''),('-MF',str(obj)+'.d','.d'),('-MQ',str(obj),'')):
        idx=args.index(flag)+1
        if args.count(flag)!=1 or args[idx]!=old:
            raise ValueError((obj,flag))
        args[idx]=str(out/obj.name)+suffix
    # With this compiler -Os introduces a new sqrtf import in hb-draw.
    # Keep that unit at its Meson setting to preserve the Solaris ABI.
    if options.function_sections:
        args.append('-ffunction-sections')
    jobs[obj.name]=args if obj.name=='hb-draw.cc.o' else args+['-Os']
if not jobs or sorted(members)!=sorted(jobs):
    raise ValueError('archive membership mismatch')

def compile_member(name):
    with (out/(name+'.log')).open('w') as log:
        sp.run(jobs[name],cwd=base,stdout=log,stderr=log,check=True)

with concurrent.futures.ThreadPoolExecutor(3) as pool:
    list(pool.map(compile_member,members))
target=out/archive.name
sp.run([ar,'rcs',target,*members],cwd=out,check=True)
if sp.check_output([ar,'t',target],text=True).splitlines()!=members:
    raise ValueError('archive order changed')
print(len(members),archive.stat().st_size,target.stat().st_size,flush=True)
