#!/bin/bash
set -euo pipefail
cd /out/media251
# Requires the matched motif-builder251 object/list and the package inventory.
test -s weld-local-types251.list
export WELD_LOCAL_TYPES251=1
MOTIF_BUILDER251=1 DIALOG251=1 LINGU_DEMAND251=1 SST251_NATIVE=1 SST251_HIDE=1 SST251_ORDER=1 TEXT_READ251=1 COMMAND_CACHE251=1 python3 merge251.py
sparc-sun-solaris2.7-strip --strip-unneeded -o weld-local-types251.so /tmp/desktop251-local/weld-local-types251/libsofficeapp.so
python3 - <<'PY'
import runpy
from pathlib import Path
Elf=runpy.run_path('symbol-layout251.py')['Elf']
old,new=(Elf(Path(n+'.so').read_bytes()) for n in ('motif-builder251','weld-local-types251'))
def symbols(e):
    return {(n,s[2] if s[3]&15==1 else 0,s[3],s[4],bool(s[5])) for n,s in zip(e.names,e.sy)}
local=set(Path('weld-local-types251.list').read_bytes().splitlines())
removed=symbols(old)-symbols(new)
assert {r[0] for r in removed}==local
assert all(r[4] and r[2] in (17,33) for r in removed)
assert not symbols(new)-symbols(old)
for e in (old,new):
    print('size',len(e.b),'symbols',len(e.sy),'non-PLT names',len(e.now),'dynstr',len(e.t))
assert old.imports(old.now)==new.imports(new.now)
assert old.imports(old.plt)==new.imports(new.plt)
PY
deps(){ readelf -d "$1"|grep -E 'NEEDED|SONAME|TEXTREL|RPATH|RUNPATH'; }
diff <(deps motif-builder251.so) <(deps weld-local-types251.so)
