"""Replay the Calc name cache and input handler, retaining dialog exports."""
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

live, dialog, base = (Path(p).resolve() for p in sys.argv[1:])
recipe = runpy.run_path(str(Path(__file__).with_name('calc-suggestions251.py')))
symbols = runpy.run_path(str(dialog/'draw-providers251.py'))['symbols']
root = Path.cwd()
objects = (base/'libsclo.so.list').read_text().splitlines()
global_object, = [Path(item) for item in objects if item.endswith('-formula-global251.o')]
units = {'inputhdl': live/'input.o', 'global': global_object}
command = (live/'compile.sh').read_text()
if command.count('unit=inputhdl\n') != 1:
    raise ValueError('review formula compile command')
for mode in ('control', 'fixed'):
    folder = root/mode
    folder.mkdir()
    shutil.copy(live/'formula-demand251.hxx', folder)
    for unit, old in units.items():
        names = {key for key, _, visibility, _ in symbols(old.read_bytes()) if visibility&3 == 0}
        src = live/f'formula-{unit}251.cxx'
        text = src.read_text()
        if mode == 'fixed':
            text = (recipe['alphabet'](text) if unit == 'global'
                    else recipe['adapt'](text, Path('/src')))
        (folder/src.name).write_text(text)
        subprocess.run(['bash', '-ec', command.replace('unit=inputhdl\n', 'unit='+unit+'\n')],
                       cwd=folder, check=True)
        data = bytearray((folder/src.with_suffix('.o').name).read_bytes())
        for key, _, visibility, pos in symbols(data):
            if key in names and visibility&3 in (1, 2):
                data[pos] &= 0xfc
        if mode == 'control' and data != old.read_bytes():
            raise ValueError(unit+' control mismatch')
        (folder/old.name).write_bytes(data)
for suffix in ('list', 'ld'):
    name = 'libsclo.so.'+suffix
    data = (base/name).read_text()
    for old in units.values():
        if objects.count(str(old)) != 1 or str(old) not in data:
            raise ValueError(old)
        data = data.replace(str(old), str(root/'fixed'/old.name))
    (root/name).write_text(data)
shutil.copy(base/'runs.o', root)
