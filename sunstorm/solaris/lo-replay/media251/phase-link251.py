"""Relink only the read-only-frame SPARC core with phase-ordered text."""
from pathlib import Path
import os
import runpy
import subprocess as sp
import sys

here = Path(__file__).resolve().parent
base, original, version, trace, runtime = (Path(x).resolve(strict=True) for x in sys.argv[1:])
work = Path.cwd()
core = 'libsofficeapp.so'
inputs = base/'readonly/inputs'
if str(runtime) not in inputs.read_text().split():
    raise ValueError('expected shared cleanup runtime')
os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1', SST251_SHARED_UNWIND=str(runtime))
import desktop251 as d


def link(folder, order):
    folder.mkdir()
    sp.run([*d.flags, '-Wl,-T,'+str(here/'readonly-frames251.ld'),
            '-Wl,--wrap=_Unwind_Resume', '-shared', '-Wl,-Bsymbolic-functions,-soname,'+core,
            '-Wl,--gc-sections,--version-script='+str(version),
            '-Wl,--section-ordering-file='+str(order), '-Wl,-Map='+str(folder/'core.map'),
            '@'+str(inputs), '-o', folder/'core'], check=True)
    sp.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded', '-o', folder/core,
            folder/'core'], check=True)


control = work/'control'
candidate = work/'candidate'
link(control, original)
sp.run(['cmp', control/core, base/'readonly'/core], check=True)
runpy.run_path(str(here/'phase-order251.py'))['prepare'](
    control/'core', control/'core.map', original, trace, work/'order.ld')
link(candidate, work/'order.ld')
runpy.run_path(str(here/'check-phase-order251.py'))['compare'](
    control/'core', candidate/'core', trace)
