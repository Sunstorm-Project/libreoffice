#!/bin/bash
set -eu
vm=$1
prefix=$2
out=../ss2-ui64/${prefix}calc
test "$(head -1 "$vm/test-mode.txt")" = ram_MiB=16
snap() {
    python3 mouse.py "$vm" wait1
    sleep 1
    magick "$vm/screen.ppm" "$out-$1.png"
}
settle() {
    python3 symbol-io251.py "$vm" "$1" 600
    snap "$1"
}
key(){ python3 mouse.py "$vm" "sendkey $1" "wait$2"; }
if [[ ${REOPEN:-0} == 0 ]]; then
    settle open
    magick "$out-open.png" -crop 1152x110+0+0 -resize 150% png:- |tesseract stdin stdout --psm 6 2>/dev/null|grep -Ei 'Calc|blank.od[s5]' || exit 4
    python3 keys.py "$vm" $'21\n' 4
    settle first
    python3 keys.py "$vm" $'=A1*2\n' 5
    settle formula
    key pgdn 4
    settle down
    key ctrl-home 4
    settle back
    key ctrl-s 7
    settle saved
    key ctrl-q 6
    mode=test
else
    settle reopen
    magick "$out-reopen.png" -crop 1152x110+0+0 -resize 150% png:- |tesseract stdin stdout --psm 6 2>/dev/null|grep -Ei 'Calc' || exit 5
    key ctrl-q 6
    mode=again
fi
for i in {1..100}; do
    if grep -aq " calc-$mode.txt" "$vm/serial.log"; then sleep 6; break; fi
    sleep 3
done
python3 symbol-io251.py "$vm" "$mode-exit" 0
cp "$vm/symbol-io.tsv" "${prefix}calc-io.tsv"
RUN_PREFIX="$prefix" bash ../ss2-ui32/collect32.sh "$vm" calc "$mode"
