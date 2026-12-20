"""Link the transformed shared and spreadsheet objects in the ordered replay."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

work = Path.cwd()
core_map, calc_map, hint = (Path(p).resolve(strict=True) for p in sys.argv[1:])
core = 'libsofficeapp.so'
calc = 'libsclo.so'
items = (work/'inputs').read_text().split()
runs = Path(items[1])
if not runs.is_absolute() or not runs.is_file() or runs.name != 'runs.o':
    raise ValueError('Expected the ordered relative initializer after crti')
os.environ.update(SST251_LOCAL_CALLS='1', STRICT='1', SST251_RELATIVE_OBJECT=str(runs))
import desktop251 as d

out = work/'linked'
out.mkdir()
d.logs = work
subprocess.run([*d.flags, '-shared', '-Wl,-Bsymbolic-functions,-soname,'+core,
                '-Wl,--gc-sections,--version-script='+str(core_map),
                '-Wl,--section-ordering-file='+str(work/'order.ld'),
                '@'+str(work/'inputs'), '-o', out/core], cwd='/tmp/check', check=True)
d.start = [*d.start, hint]
d.flags = [*d.flags, '-Wl,--gc-sections,--version-script='+str(calc_map),
           '-Wl,--section-ordering-file='+str(work/(calc+'.order'))]
d.liblists[calc] = work/(calc+'.list')
# Preserve the CSV and Chinese conversion splits when deriving dependencies
# from the original unsplit Calc library.
if d.link(calc, out, omit={'libicui18n.so.78', 'liborcus-parser-0.21.so.0',
                           'libtextconversiondlgslo.so'}):
    raise RuntimeError((work/calc).read_text()[-1500:])
if os.environ.get('SST251_KEEP_CORE_SYMBOLS') == '1':
    shutil.copyfile(out/core, work/'core.unstripped')
for name in (core, calc):
    subprocess.run(['sparc-sun-solaris2.7-strip', '--strip-unneeded', out/name], check=True)
