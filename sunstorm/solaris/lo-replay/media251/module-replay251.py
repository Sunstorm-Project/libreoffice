"""Replay a placed Writer, Calc and Draw build using the matching SS2 trace."""
import argparse
import os
from pathlib import Path
import runpy
import subprocess as sp
import sys

parser = argparse.ArgumentParser()
for arg in ('profiles','modules','formatter','formula','out'):
    parser.add_argument(arg, type=Path)
args = parser.parse_args()
profiles, root, formatter, formula, out = (p.resolve() for p in vars(args).values())
out.mkdir()
recipes = Path(__file__).resolve().parent
tools = runpy.run_path(str(recipes/'module-private251.py'))
os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1')
import desktop251 as d
flags, start = d.flags, d.start
d.logs = out
for name, app, hint in zip(tools['modules'], ('writer','calc','draw'),
                           (d.root/'info',formatter,d.root/'preview-demand')):
    base = formula if app == 'calc' else root/'stripped'
    d.start = [*start,hint/'hint.o']
    d.liblists[name] = formula/'objects.list' if app == 'calc' else root/(name+'.list')
    control = out/app/'control'
    candidate = out/app/'candidate'
    layout = out/(name+'.order')
    cmd = [sys.executable, recipes/'mapped-order251.py',control/name,
           profiles/(name+'.tsv'),control/'layout.map',profiles/'tags52','--app',app]
    for dest in (control,candidate):
        dest.mkdir(parents=True)
        order = root/(name+'.order')
        if dest == candidate:
            order = layout
            with layout.open('w') as f:
                print('.text : {',file=f,flush=True)
                sp.run(cmd,stdout=f,check=True)
                print('}',file=f)
        d.flags = [*flags,'-Wl,--version-script='+str(root/(name+'.map')),
                   '-Wl,--section-ordering-file='+str(order),'-Wl,-Map='+str(dest/'layout.map')]
        if d.link(name,dest):
            raise RuntimeError((out/name).read_text()[-1000:])
        stripped = out/('original' if dest == control else 'updated')
        stripped.mkdir(exist_ok=True)
        sp.run(['sparc-sun-solaris2.7-strip','--strip-unneeded','-o',stripped/name,dest/name],check=True)
        if dest == control and tools['digest'](base/name) != tools['digest'](stripped/name):
            raise ValueError('control differs '+name)
        if tools['contract'](base/name) != tools['contract'](stripped/name):
            raise ValueError('module ABI differs '+name)
    with (out/(name+'.pages')).open('w') as f:
        sp.run([*cmd,'--compare',candidate],stdout=f,check=True)
    print(name,(out/(name+'.pages')).read_text().splitlines()[1:3],flush=True)
