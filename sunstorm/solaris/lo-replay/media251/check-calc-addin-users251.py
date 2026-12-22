# SPDX-License-Identifier: MPL-2.0
"""Rebuild every other Calc user of the private add-in record with both headers."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import runpy
import subprocess
import sys

here = Path(__file__).resolve().parent
src = Path('/src')
build = Path('/tmp/check')
header, out = [Path(x).resolve() for x in sys.argv[1:]]
out.mkdir()
users = {p.relative_to(src).with_suffix('').as_posix() for p in (src/'sc').rglob('*.cxx')
         if b'#include <addincol.hxx>' in p.read_bytes()}
users.remove('sc/source/core/data/funcdesc')
users.remove('sc/source/core/tool/addincol')
if len(users) != 9:
    raise ValueError(('check Calc add-in consumers',users))
desktop = runpy.run_path(str(here/'desktop-objects251.py'))
commands = desktop['recipes'](users, src, build, out/'commands', ['sc','scfilt'])
for part in ('control','trial'):
    (out/part).mkdir()


def check(stem):
    files = []
    for part in ('control','trial'):
        target = out/part/(Path(stem).name+'.o')
        flags = commands[stem].copy()
        flags[flags.index('-o')+1] = str(target)
        if part == 'trial':
            flags.insert(1, '-I'+str(header))
        flags.extend(['-MD','-MF', str(target.with_suffix('.d'))])
        with target.with_suffix('.log').open('w') as stream:
            subprocess.run(flags,cwd=src,stdout=stream,stderr=subprocess.STDOUT,check=True)
        expected = (src/'sc/inc' if part == 'control' else header)/'addincol.hxx'
        if str(expected) not in target.with_suffix('.d').read_text():
            raise ValueError(('header not selected', stem, part))
        files.append(target.read_bytes())
    if files[0] != files[1]:
        raise ValueError(('changed add-in consumer',stem))
    print('matched',stem,len(files[0]),flush=True)


with ThreadPoolExecutor(3) as workers:
    list(workers.map(check, sorted(users)))
