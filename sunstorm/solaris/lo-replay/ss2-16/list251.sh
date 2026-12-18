#!/bin/bash
# Fresh traced Calc guest, blank sheet with A1 selected.
set -eu
vm=$1
prefix=$2
case $prefix in ''|*[!a-zA-Z0-9_-]*) exit 2;; esac
mouse(){ python3 mouse.py "$vm" "$@"; }
name(){
    mouse 'sendkey ctrl-shift-t' wait1 'sendkey ctrl-a' wait1
    python3 keys.py "$vm" "$1" 1
    mouse 'sendkey ret' wait3
}
python3 keys.py "$vm" $'21\n' 3
python3 keys.py "$vm" $'=A1*2\n' 4
mouse 'sendkey ctrl-home' wait1 'sendkey shift-down' wait1
name first
mouse 'sendkey ctrl-home' wait1
name second
mouse 'sendkey alt-i' wait3 'sendkey home' 'sendkey down' 'sendkey down' 'sendkey down' wait1 'sendkey ret' wait7
sleep 1
magick "$vm/screen.ppm" "../ss2-ui64/$prefix-open.png"
capture(){
    local tag=$1
    shift
    mouse "$@"
    sleep 1
    magick "$vm/screen.ppm" "../ss2-ui64/$prefix-$tag.png"
}
again(){
    mouse 'sendkey esc' wait4 'sendkey alt-i' wait2 'sendkey home' 'sendkey down' 'sendkey down' 'sendkey down' wait1 'sendkey ret' wait5
}
capture enabled 'sendkey spc' wait2 'sendkey tab' wait2
capture second 'sendkey down' wait2
again
capture help 'sendkey spc' wait1 'sendkey tab' wait1 'sendkey down' wait1 'sendkey up' wait1 'sendkey tab' wait1 'sendkey ret' wait9
again
capture layout 'sendkey spc' wait1 'sendkey ret' wait8
mouse 'sendkey esc' wait5
python3 mouse.py "$vm" "sendkey ctrl-s" wait20 "sendkey ctrl-q" wait8
for n in {1..45}; do if grep -aq '^dialog251 ' "$vm/serial.log"; then sleep 2; break; fi; sleep 2; done
grep -a '^dialog251 ' "$vm/serial.log" | tee "../ss2-ui64/$prefix.log"
RUN_PREFIX="$prefix-" bash ../ss2-ui32/collect32.sh "$vm" calc test
python3 check-list251.py "$prefix"
