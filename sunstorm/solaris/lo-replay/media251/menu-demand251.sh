#!/bin/bash
# Run in fresh scratch with batch 169 as the input directory.
set -euo pipefail
base=$1
dest=$PWD
media=$(cd "$(dirname "$0")" && pwd)
test "$base" != "$dest"
source <(head -8 /out/media251/native-ui251.sh)
src=/out/media251/menubarmanager251.cxx
unit=menubarmanager251.o
python3 "$media/defer-menu251.py" "$src" "$dest/menubarmanager251.cxx"
cmd=(sparc-sun-solaris2.7-g++ -I/src/framework/inc "${flags[@]}" -I/src/framework/source/uielement
    -UVCL_DLLIMPLEMENTATION -DFWK_DLLIMPLEMENTATION -ffunction-sections -c)
"${cmd[@]}" "$src" -o "$dest/control.o"
cmp "$dest/control.o" "$base/$unit"
cd "$dest"
"${cmd[@]}" menubarmanager251.cxx -o "$unit"
python3 - "$base" "$unit" <<'PY'
from pathlib import Path
import sys
base = Path(sys.argv[1])
old = str(base/sys.argv[2])
new = str(Path.cwd()/sys.argv[2])
for name in ('inputs', 'order.ld'):
    s = (base/name).read_text()
    if (name == 'inputs' and s.split().count(old) != 1) or old not in s:
        raise ValueError(name)
    Path(name).write_text(s.replace(old, new))
for name in ('libsclo.so.list','libsclo.so.order','desktop251.py','language-link251.py'):
    Path(name).write_bytes((base/name).read_bytes())
PY
