"""Resolve text ranges for touch251 using a prior full SS2 execution trace."""
import argparse
from pathlib import Path
import runpy

tools = runpy.run_path(str(Path(__file__).with_name('executed251.py')))
parser = argparse.ArgumentParser()
for name in ('run', 'prior', 'current'):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
tags = [row.split() for row in (args.run/'tags52').read_text().splitlines()]
if [int(i) for i,t in tags] != list(range(1,32)):
    raise ValueError('incomplete phase list')
for module,app in [('sofficeapp',''), ('sc','calc-'), ('sw','writer-'), ('sd','draw-')]:
    name = 'lib'+module+('' if not app else 'lo')+'.so'
    path = (args.current/name).resolve()
    address, _, previous = tools['code'](args.prior/name)
    base, = tools['infer'](args.run/'blocks52', address, previous)
    start, offset, text = tools['code'](path)
    if start+base+len(text) > 2**32 or len(str(path))>1023 or len(str(path).split())!=1:
        raise ValueError(path)
    mask = sum(1<<int(i) for i,t in tags if t.startswith(app))
    print(f'{mask:x} {start+base:x} {offset:x} {len(text):x} {path}')
