#!/bin/bash
# Use after login with a new UFS overlay and a focused CDE terminal.
set -eu
vm=$1
tag=$2
mode=${3:-test}
grep -qx ram_MiB=16 "$vm/test-mode.txt"
grep -qx disk_bytes_per_second=4194304 "$vm/test-mode.txt"
case $tag in k16a) preload='SST251_EAGER_KEYS=1';; types16a|types16b|header16|icu16) preload='SST251_NATIVE_WELD=1 SST251_SPIN=1';; k16b|fault16|order16) preload=;; *) exit 2;; esac
out=../ss2-ui64/$tag
case $mode in
 test) pre='mount -F lofs -o ro /export/home/lo251 /mnt; '; arg=; suffix=;;
 again) pre=; arg=reopen; suffix=-again;;
 *) exit 2;;
esac
io(){ python3 symbol-io251.py "$vm" "$1" "$2"; }
snap(){
    io "$1" 900
    python3 mouse.py "$vm" wait1
    sleep 1
    magick "$vm/screen.ppm" "$out-$1.png"
}
key(){ python3 mouse.py "$vm" "sendkey $1" "wait$2"; }
io "$mode-base" 0
offset=$(wc -c <"$vm/serial.log")
if [[ ( $tag == types16[ab] || $tag == header16 || $tag == icu16 ) && -n $pre ]]; then
    python3 keys.py "$vm" "$pre"$'\n' 2
    pre=
fi
python3 keys.py "$vm" "${pre}cd /var/tmp; umask 077; SST251_ASYNC_FORM=1 SST251_DEFER_MESSAGE=1 SST251_LINGU_DEMAND=1 $preload /bin/ksh /mnt/exercise251.sh calc $arg; grep keys251 lo251.*/log >/dev/cua/a"$'\n' 3
sleep 35
if [[ $mode == test ]]; then
    snap blank
    reference=../ss2-ui64/keysb-blank.png
    if [[ $tag == header16 || $tag == icu16 ]]; then reference=../ss2-ui64/header64-blank.png; fi
    python3 - "$out-blank.png" "$reference" <<'PY'
from PIL import Image,ImageChops
import sys
a,b=[Image.open(p).convert('RGB').crop((20,170,640,350)) for p in sys.argv[1:]]
assert sum(ImageChops.difference(a,b).convert('L').histogram()[1:])<300,'check grid'
PY
    python3 keys.py "$vm" $'21\n' 4
    snap first
    python3 keys.py "$vm" $'=A1*2\n' 5
    snap formula
    if [[ $tag == fault16 || $tag == order16 || $tag == types16[ab] || $tag == header16 || $tag == icu16 ]]; then
        python3 keys.py "$vm" $'21\n' 4
        snap repeat
        python3 keys.py "$vm" $'=A3*2\n' 5
        snap recalc
    fi
    key ctrl-home 4
    snap home
    key ctrl-minus 5
    snap shortcut
    key esc 4
    snap cancel
    key ctrl-minus 5
    snap again
    key esc 4
    key pgdn 4
    snap scroll
    key ctrl-home 4
    snap back
    key ctrl-s 8
    snap saved
else
    snap reopen
    python3 check-cells251.py "$out-saved.png" "$out-reopen.png"
fi
key ctrl-q 6
for i in {1..140};do
    if grep -aq " calc-$mode.txt" "$vm/serial.log"; then sleep 12; break; fi
    sleep 3
done
io "$mode-exit" 0
cp "$vm/symbol-io.tsv" "$tag-io.tsv"
tail -c "+$((offset+1))" "$vm/serial.log" | tr -d '\r' | sed -n 's/^[^:]*:keys251 /keys251 /; /^keys251 /p' >"$out$suffix.log"
RUN_PREFIX="$tag-" bash ../ss2-ui32/collect32.sh "$vm" calc "$mode"
if [[ $mode == again ]]; then
    python3 - "$out.log" "$out-again.log" <<'PY'
from collections import Counter
from pathlib import Path
import sys
old,new=map(Path,sys.argv[1:])
before=Counter(old.read_text().splitlines())
total=Counter(new.read_text().splitlines())
assert before and total==before+before,(before,total)
new.with_suffix('.both').write_text(new.read_text())
new.write_text(''.join(line+'\n' for line in (total-before).elements()))
PY
fi
