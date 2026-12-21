#!/bin/bash
# Prepare the indexed command object and a private merged-core input list.
set -euo pipefail
recipe=$(cd "$(dirname "$0")" && pwd)
base=$(cd "$1" && pwd)
registry=$(cd "$2" && pwd)
mkdir "$3"
work=$(cd "$3" && pwd)
cd "$work"
cp /out/media251/libfwklo.native .
python3 "$recipe/command-cache251.py"
python3 "$recipe/command-table251.py" "$registry" >command-table251.inc
cmp /out/media251/command-table251.inc command-table251.inc
python3 "$recipe/command-index251.py" "$work"
cp "$recipe/command-index251.hxx" .
test "$(sed -n '4p' "$recipe/native-ui251.sh")" = 'w=/tmp/check/workdir'
test "$(sed -n '8p' "$recipe/native-ui251.sh" | tail -c 2)" = ')'
source <(sed -n '4,8p' "$recipe/native-ui251.sh")
for unit in command-cache251 command-index251; do
    sparc-sun-solaris2.7-g++ -I/src/framework/inc "${flags[@]}" \
        -UVCL_DLLIMPLEMENTATION -DFWK_DLLIMPLEMENTATION -I/src/framework/source/uielement \
        -c "$unit.cxx" -o "$unit.o"
done
cmp /out/media251/command-cache251.o command-cache251.o
python3 - "$base" <<'PY'
from pathlib import Path
import shutil
import sys

base = Path(sys.argv[1])
old = '/out/media251/command-cache251.o'
new = str(Path('command-index251.o').resolve())
if any(c.isspace() or c in '()' for c in new):
    raise ValueError(new)
for file in ('inputs', 'order.ld'):
    text = (base/file).read_text()
    if ((file == 'inputs' and text.split().count(old) != 1) or
            (file == 'order.ld' and text.count(old+'(.text)') != 1)):
        raise ValueError('unexpected command-cache link reference in '+file)
    Path(file).write_text(text.replace(old, new))
Path('maps').mkdir()
shutil.copyfile(base/'maps/libsofficeapp.so.map', 'maps/libsofficeapp.so.map')
PY
