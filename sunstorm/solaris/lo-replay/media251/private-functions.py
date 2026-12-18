"""Measure selectively hiding unique C++ functions within merged desktop."""
from pathlib import Path
import re,subprocess
base=Path('/tmp/desktop251-local')
merged=base/'merge'
members=set((merged/'members').read_text().splitlines())
def symbols(p):
    for line in subprocess.check_output(['readelf','-W','--dyn-syms',p],text=True).splitlines():
        s=line.split()
        if len(s)>=8 and s[7].startswith('_Z'): yield s
keep=set()
for p in (base/'lib').iterdir():
    if p.name in members or not re.search(r'(\.so(\.\d+)*|soffice.bin)$',p.name):continue
    keep.update(v[7].split('@')[0] for v in symbols(p))
names=sorted(v[7] for v in symbols(merged/'libsofficeapp.so') if v[3:6]==['FUNC','GLOBAL','DEFAULT'] and v[6]!='UND' and v[7] not in keep and re.fullmatch('_Z[A-Za-z0-9_]+',v[7]))
print(len(names),'unreferenced strong C++ functions, total name bytes',sum(len(n)+1 for n in names))
assert names
(merged/'private.map').write_text('{ local:\n' + ''.join('  '+n+';\n' for n in names)+'};\n')
