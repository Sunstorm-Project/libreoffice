"""Compare the two staged private runtimes under the suite lookup model."""
from pathlib import Path
import runpy
import sys

mod = runpy.run_path(str(Path(__file__).with_name('runtime-exports251.py')))
ops, runtime = mod['ops'], mod['runtime']
Elf, requests, check = ops['Elf'], ops['requests'], ops['check']
old, new = map(Path, sys.argv[1:])
names = mod['private'](old)
a, b = (mod['Image'](root/runtime) for root in (old, new))
check(a.defs-b.defs == names and b.defs <= a.defs and a.needed == b.needed,
      'wrong private runtime surface')
for path in old.rglob('*'):
    rel = path.relative_to(old)
    if path.is_file() and rel != runtime:
        check(path.read_bytes() == (new/rel).read_bytes(), rel)
before, after = (Elf((root/runtime).read_bytes()) for root in (old, new))
check(len(after.b) < len(before.b), 'runtime grew')
for app in ops['apps']:
    core, module = (requests(Elf((old/runtime.parent/n).read_bytes()))
                    for n in (ops['core'], app))
    for pages in (8, 32, 64, 128, 256):
        values = [ops['model'](elf, core + requests(elf) + module, pages)
                  for elf in (before, after)]
        print(app, pages, *values)
        check(values[1] <= values[0], 'lookup regression')
