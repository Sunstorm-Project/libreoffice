#!/bin/bash
# Rebuild the single changed Pixman translation unit and its matching control.
set -euo pipefail
recipes=$(cd "$(dirname "$0")" && pwd)
root=$(realpath "$1")
mkdir "$root"
cd "$root"
source <(sed -n '3p;5,14p' "$recipes/build.sh")
link+=(-Wl,-Bsymbolic-functions)
source <(sed -n '1,5p;7,9p' "$recipes/deps.inc")
python3 "$recipes/glyph-slots251.py" "$t/pixman/pixman/pixman-glyph.c" trial.c
for mode in control trial; do
    mkdir "$mode"
    (
        cd "$mode"
        python3 - "$b" "$mode" <<'PY'
import json,shlex,subprocess,sys
from pathlib import Path
build = Path(sys.argv[1])
recipe, = [v for v in json.loads((build/'compile_commands.json').read_text())
           if v['file'] == '../pixman/pixman-glyph.c']
cmd = shlex.split(recipe['command'])
if cmd[0]!='sparc-sun-solaris2.7-gcc' or '-mcpu=v7' not in cmd or cmd[-2:]!=['-c',recipe['file']]:
    raise ValueError('review Pixman command')
out = Path.cwd()/'glyph.o'
cmd[cmd.index('-MF')+1] = str(out.with_suffix('.d'))
cmd[cmd.index('-o')+1] = str(out)
if sys.argv[2]=='trial':
    cmd[-1] = str(out.parent.parent/'trial.c')
subprocess.run(cmd,cwd=build,check=True)
if sys.argv[2]=='control' and out.read_bytes() != (build/recipe['output']).read_bytes():
    raise ValueError('wrong glyph object control')
PY
        count=0
        all=()
        for item in "${objs[@]}"; do
            if [[ "$item" == */pixman-glyph.c.o ]]; then
                all+=("$PWD/glyph.o")
                count=$((count+1))
            else
                all+=("$b/$item")
            fi
        done
        test "$count" = 1
        so=libpixman-1.so.0
        rel251 "$so" "${all[@]}"
        sparc-sun-solaris2.7-strip --strip-unneeded "$so"
        sha256sum "$so"
        wc -c "$so"
    )
done
