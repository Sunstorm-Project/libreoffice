#!/bin/bash
# Run with Calc on a fresh blank sheet, A1 focused and tracing to serial on exit.
set -eu
vm=$1
prefix=$2
case $prefix in ''|*[!a-zA-Z0-9_-]*) exit 2;; esac
out=../ss2-ui64/$prefix
snapshot(){
    local tag=$1
    shift
    python3 mouse.py "$vm" "$@"
    sleep 1
    magick "$vm/screen.ppm" "$out-$tag.png"
}
snapshot open "sendkey 9" wait1 "sendkey tab" wait2 "sendkey 2" "sendkey 1" wait1 "sendkey ret" wait2 "sendkey ctrl-home" wait2 "sendkey ctrl-minus" wait6
snapshot left "sendkey down" wait2 "sendkey spc" wait2
snapshot cancel "sendkey esc" wait3
snapshot repeat "sendkey ctrl-minus" wait4
snapshot applied "sendkey down" wait1 "sendkey spc" wait1 "sendkey ret" wait5
python3 mouse.py "$vm" "sendkey down" wait1
python3 keys.py "$vm" $'=A1*2\n' 5
sleep 1; magick "$vm/screen.ppm" "$out-formula.png"
python3 mouse.py "$vm" "sendkey ctrl-s" wait20 "sendkey ctrl-q" wait8
for n in {1..45}; do if grep -aq '^dialog251 ' "$vm/serial.log"; then sleep 2; break; fi; sleep 2; done
grep -a '^dialog251 ' "$vm/serial.log" | tee "$out.log"
RUN_PREFIX="$prefix-" bash ../ss2-ui32/collect32.sh "$vm" calc test
python3 check-radio251.py "$prefix"
