# SPDX-License-Identifier: MPL-2.0
"""Replay the split Calc units with the existing export visibility."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import runpy
import shlex
import subprocess
import sys

here = Path(__file__).resolve().parent
modules, details, output = map(lambda x: Path(x).resolve(), sys.argv[1:])
source = Path('/src')
commands = (modules/'commands').read_text().splitlines()
symbols = runpy.run_path(str(here/'draw-providers251.py'))['symbols']
generate = runpy.run_path(str(here/'calc-addin-text251.py'))['generate']
output.mkdir()
generate(source, details, output/'trial')
headers = Path('/tmp/check/workdir/UnoApiHeadersTarget/scaddins/comprehensive/com/sun/star/sheet/addin')
runpy.run_path(str(here/'check-calc-catalog251.py'))['verify'](
    source, headers, output/'trial/addincol.cxx')
(output/'control').mkdir()
units = dict(funcdesc='core/data/funcdesc', cellsh1='ui/view/cellsh', addincol='core/tool/addincol')


def compile(name):
    stem = 'sc/source/'+units[name]
    line, = [s for s in commands if ' -c $S/'+stem+'.cxx ' in s]
    cmd = line[line.index('sparc-sun-solaris2.7-g++ '):]
    for key,value in (('$S/', '/src/'), ('$W/', '/tmp/check/workdir/'),
                      ('$B/', '/tmp/check/'), ('$I/', '/tmp/check/instdir/')):
        cmd = cmd.replace(key,value)
    args = shlex.split(cmd)
    if '-fPIC' not in args or set(args)&{'&&','-MD','-MMD','-MF'}:
        raise ValueError('unexpected compilation flags')
    if name == 'cellsh1':
        args.extend(['-I/src/sc/source/ui/view','-I/src/svx/inc'])
    args.append('-ffunction-sections')
    if name == 'addincol':
        control = source/(stem+'.cxx')
        old = modules/'split'/(stem+'.o')
    else:
        control = details/(name+'.cxx')
        old = details/(name+'.o')
    for mode in ('control', 'trial'):
        folder = output/mode
        obj = folder/(name+'.o')
        flags = args.copy()
        flags[flags.index('-o')+1] = str(obj)
        flags[flags.index('-c')+1] = str(control if mode == 'control' else folder/control.name)
        if mode == 'trial':
            flags.insert(1, '-I'+str(folder))
        with (folder/(name+'.log')).open('w') as log:
            subprocess.run(flags,cwd=source,stdout=log,stderr=subprocess.STDOUT,check=True)
        data = bytearray(obj.read_bytes())
        if name == 'funcdesc':
            visible = {n for n,d,o,pos in symbols(old.read_bytes()) if o&3==0}
            for n,d,o,pos in symbols(data):
                if n in visible and o&3 in (1,2):
                    data[pos] &= 0xfc
            obj.write_bytes(data)
        if mode == 'control' and data != old.read_bytes():
            raise ValueError((name,'control mismatch'))
        print(mode,name,len(data),flush=True)


with ThreadPoolExecutor(3) as pool:
    list(pool.map(compile,units))
