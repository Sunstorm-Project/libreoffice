#!/bin/bash
# Use only in the private Calc exercise with a new blank sheet on GX.
set -eu
vm=$1
prefix=$2
case $prefix in ''|*[!a-zA-Z0-9_-]*) exit 2;; esac
capture() {
    local tag=$1
    shift
    python3 mouse.py "$vm" "$@"
    sleep 1
    magick "$vm/screen.ppm" "../ss2-ui64/$prefix-$tag.png"
}
menu=("sendkey alt-o" wait2 "sendkey home" "sendkey down" "sendkey down" "sendkey down" "sendkey down" "sendkey down" "sendkey down")
finish=("sendkey right" wait1 "sendkey ret" wait6)
column=("${menu[@]}" "sendkey down" "${finish[@]}")
capture open "${column[@]}"
capture up "sendkey up" wait2
capture reopen "sendkey esc" wait3 "${column[@]}"
capture typed "sendkey home" "sendkey shift-end" "sendkey 1" "sendkey dot" "sendkey 2" wait2 "sendkey up" wait2
capture row "sendkey ret" wait4 "${menu[@]}" "${finish[@]}"
capture down "sendkey home" "sendkey shift-end" "sendkey 0" "sendkey dot" "sendkey 5" wait1 "sendkey down" wait2
python3 mouse.py "$vm" "sendkey ret" wait3 "sendkey 2" "sendkey 1" "sendkey ret" wait3
set -e
python3 mouse.py "$vm" "sendkey ctrl-home" wait1 "sendkey down" wait2
python3 keys.py "$vm" $'=A1*2\n' 6; sleep 1; magick "$vm/screen.ppm" ../ss2-ui64/${prefix}-applied.png
python3 mouse.py "$vm" "sendkey ctrl-s" wait20 "sendkey ctrl-q" wait9; for i in {1..25}; do if grep -aq '^dialog251 ' "$vm/serial.log"; then sleep 3; break; fi; sleep 2; done
grep -a '^dialog251 ' "$vm/serial.log" >../ss2-ui64/${prefix}.log
RUN_PREFIX=${prefix}- bash ../ss2-ui32/collect32.sh "$vm" calc test
python3 check-metric251.py ../ss2-ui32/${prefix}-strip-calc.ods 1.30 0.40
python3 - "../ss2-ui64/$prefix.log" <<'PY'
from pathlib import Path
import sys
lines=Path(sys.argv[1]).read_text().splitlines()
assert lines.count('dialog251 async Motif')==3
assert not any('fallback' in line for line in lines)
assert [line.rpartition('=')[2] for line in lines if 'async response=' in line]==['0','1','1']
assert [line.rpartition('=')[2] for line in lines if ' step=' in line and not line.endswith('=0')]==['1','1','-1']
PY
