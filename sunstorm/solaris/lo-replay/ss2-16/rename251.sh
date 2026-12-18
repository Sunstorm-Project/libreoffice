#!/bin/bash
# Start with Rename Sheet open on Sheet1 in a private Calc exercise fixture.
set -eu
vm=$1
prefix=$2
case "$prefix" in ''|*[!a-zA-Z0-9_-]*) exit 2;; esac
out=../ss2-ui64/${prefix}rename
snapshot(){
    python3 mouse.py "$vm" wait1
    sleep 1
    magick "$vm/screen.ppm" "$out-$1.png"
}
key(){ python3 mouse.py "$vm" "sendkey $1" "wait$2"; }
snapshot open
python3 keys.py "$vm" 'Bad/Name' 2
key ret 6
snapshot invalid
key ret 5
snapshot retry
key esc 4
key alt-s 4
key h 5
snapshot fresh
python3 keys.py "$vm" 'CancelMe' 3
snapshot editing
key esc 4
snapshot cancel
key alt-s 3
key h 5
snapshot reopened
python3 keys.py "$vm" 'Budget' 3
snapshot valid
key ret 6
snapshot committed
python3 keys.py "$vm" $'21\n' 4
python3 keys.py "$vm" $'=A1*2\n' 5
snapshot formula
key ctrl-s 17
key ctrl-q 8
for n in {1..35}; do
    if grep -aq ' calc-test.txt' "$vm/serial.log"; then sleep 6; break; fi
    sleep 3
done
grep -a '^dialog251 ' "$vm/serial.log" > "$out.log" || :
cat "$out.log"
RUN_PREFIX="$prefix" bash ../ss2-ui32/collect32.sh "$vm" calc test
python3 check-rename251.py "$prefix"
