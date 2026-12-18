#!/bin/bash
set -eu
cd "$(dirname "$0")/../ss2-16"
prefix=${RUN_PREFIX:-}
case "$prefix" in *[!a-zA-Z0-9_-]*) exit 2;; esac
vm=$1
app=$2
mode=$3
case "$app" in writer) ext=odt;; calc) ext=ods;; draw) ext=odg;; *) exit 2;; esac
if test "$mode" = test; then
    python3 ../media251/verify-saved.py "$vm/serial.log" "../ss2-ui32/${prefix}strip-$app.$ext"
fi
python3 ../media251/metrics251.py "$vm/serial.log" "$app-$mode.txt" "../ss2-ui32/${prefix}strip-$app-$mode.txt"
python3 - "$vm/serial.log" "$app-$mode.vmstat" "$prefix" <<'PY'
from pathlib import Path
import runpy,sys
lines=Path(sys.argv[1]).read_bytes().splitlines()
i=max(i for i,x in enumerate(lines) if x.endswith((' '+sys.argv[2]).encode()))
decode=runpy.run_path('../media251/verify-saved.py')['decode']
b=b''.join(decode(l) for l in lines[i+1:lines.index(b'end',i)] if l)
Path('../ss2-ui32/'+sys.argv[3]+sys.argv[2]).write_bytes(b)
print(b.decode().splitlines()[1])
print(b.decode().splitlines()[-1])
PY
