"""Replay the live spelling input handler, retaining Calc's dialog exports."""
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

live, dialog, base = (Path(p).resolve() for p in sys.argv[1:])
adapt = runpy.run_path(str(Path(__file__).with_name('calc-suggestions251.py')))['adapt']
symbols = runpy.run_path(str(dialog/'draw-providers251.py'))['symbols']
root = Path.cwd()
old = live/'input.o'
names = {key for key, _, visibility, _ in symbols(old.read_bytes()) if visibility&3 == 0}
for mode in ('control','fixed'):
    folder = root/mode
    folder.mkdir()
    shutil.copy(live/'formula-demand251.hxx',folder)
    src = live/'formula-inputhdl251.cxx'
    text = src.read_text()
    if mode == 'fixed':
        text = adapt(text,Path('/src'))
    (folder/src.name).write_text(text)
    subprocess.run(['bash',live/'compile.sh'],cwd=folder,check=True)
    data = bytearray((folder/'formula-inputhdl251.o').read_bytes())
    for key, _, visibility, pos in symbols(data):
        if key in names and visibility&3 in (1,2):
            data[pos] &= 0xfc
    if mode == 'control' and data != old.read_bytes():
        raise ValueError('input handler control mismatch')
    (folder/'input.o').write_bytes(data)
for suffix in ('list','ld'):
    name = 'libsclo.so.'+suffix
    data = (base/name).read_text()
    if suffix == 'list' and data.splitlines().count(str(old)) != 1:
        raise ValueError(old)
    (root/name).write_text(data.replace(str(old), str(root/'fixed/input.o')))
shutil.copy(base/'runs.o', root)
