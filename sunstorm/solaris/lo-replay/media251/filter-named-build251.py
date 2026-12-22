# SPDX-License-Identifier: MPL-2.0
"""Rebuild the current filter cache against a checked SPARC library."""
from pathlib import Path
import os
import runpy
import shutil
import subprocess as sp
import sys

if len(sys.argv) != 3:
    raise SystemExit('filter-named-build251.py REFERENCE_LIBRARY NEW_DIRECTORY')
reference, work = (Path(x).resolve() for x in sys.argv[1:])
media = Path(__file__).resolve().parent
lib = 'libfilterconfiglo.so'
if not reference.is_file() or reference.name != lib:
    raise ValueError(reference)
work.mkdir()
os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1')
import desktop251 as desktop

# The object list supplies the link order. Require the current gbuild
# link command to agree before compiling any source from the overlay.
src, build = Path('/src'), Path.cwd()
folder = Path('filter/source/config/cache')
root = build/'workdir/CxxObject'
objects = desktop.liblists[lib].read_text().split()
units = [Path(item).relative_to(root) for item in objects]
if (not units or len(set(units)) != len(units)
        or any(p.parent != folder or p.suffix != '.o' for p in units)):
    raise ValueError(('review filter objects', units))
log = work/'commands'
stems = {str(p.with_suffix('')) for p in units}
recipes = runpy.run_path(str(media/'desktop-objects251.py'))['recipes']
commands = recipes(stems, src, build, log, ['filterconfig'])
link, = [line.split() for line in log.read_text().splitlines()
         if ' -shared ' in line and line.rstrip().endswith(' -o $I/program/'+lib)]
if [arg for arg in link if arg.endswith('.o')] != ['$W/CxxObject/'+str(p) for p in units]:
    raise ValueError('review filter link order and membership')

shutil.copytree(src/folder, work/folder)
for script in [media.parent/'filter-storage.py', media/'filter-named251.py', media/'filter-entry251.py',
               media/'filter-detect251.py']:
    sp.run([sys.executable, script, work], check=True)
for unit in units:
    cmd = commands[str(unit.with_suffix(''))]
    cmd[cmd.index('-c')+1] = work/unit.with_suffix('.cxx')
    cmd[cmd.index('-o')+1] = work/unit
    sp.run([*cmd, '-I'+str(src/folder)], cwd=src, check=True)

desktop.start.append(desktop.module_hint(work, media))
desktop.liblists[lib] = work/'objects.list'
desktop.liblists[lib].write_text(' '.join(str(work/p) for p in units)+'\n')
desktop.logs = work/'logs'
desktop.logs.mkdir()
if desktop.link(lib, work):
    raise RuntimeError((desktop.logs/lib).read_text())
sp.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded', work/lib], check=True)


def contract(path):
    symbols = sp.check_output(['sparc-sun-solaris2.7-nm', '-D', '-P', path], text=True)
    dynamic = sp.check_output(['sparc-sun-solaris2.7-readelf', '-d', path], text=True)
    return (sorted(line.split()[:2] for line in symbols.splitlines()),
            [line for line in dynamic.splitlines() if '(NEEDED)' in line or '(SONAME)' in line])


if contract(reference) != contract(work/lib):
    raise RuntimeError('filter dynamic contract changed')
sp.run(['cmp', reference, work/lib], check=True)
print(len(units), 'filter objects reproduced', (work/lib).stat().st_size, 'bytes')
