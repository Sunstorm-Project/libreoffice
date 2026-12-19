"""Check the paired, unstripped native core and stripped PNG provider."""
from pathlib import Path
import re
import subprocess as sp
import sys

core, provider = map(Path, sys.argv[1:])
if provider.name != 'libsstpngwrite.so':
    raise SystemExit('Unexpected PNG provider filename')
dyn = sp.check_output(['readelf', '-d', core], text=True)
if provider.name in dyn:
    raise SystemExit('PNG writer loaded by core dynamic dependency')
nm = sp.check_output(['sparc-sun-solaris2.7-nm', core], text=True)
for reader in ('png_read_info', 'png_read_row'):
    if not re.search(r' [tT] ' + reader + r'$', nm, re.M):
        raise SystemExit('Missing PNG reader: ' + reader)
if re.search(r' png_(?:write|create_write|destroy_write)', nm):
    raise SystemExit('PNG writer pulled into native core')
deps = sp.check_output(['readelf', '-d', provider], text=True)
if 'TEXTREL' in deps or set(re.findall(r'NEEDED.*?\[(.*?)\]', deps)) - {
        'libsolcompat.so.1', 'libm.so.1', 'libc.so.1'}:
    raise SystemExit('Unexpected PNG provider dependencies or text relocations')
exports = sp.check_output(['sparc-sun-solaris2.7-nm', '-D', '--defined-only', provider], text=True)
if [row.split()[-1] for row in exports.splitlines() if row.strip()] != ['sunstorm_png_write_v1']:
    raise SystemExit('Unexpected PNG provider interface')
print('Native PNG read/write split verified')
