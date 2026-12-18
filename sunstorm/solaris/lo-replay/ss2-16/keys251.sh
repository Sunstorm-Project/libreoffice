#!/bin/bash
set -eu
vm=$1
prefix=$2
case $prefix in ''|*[!a-zA-Z0-9_-]*) exit 2;; esac
out=../ss2-ui64/$prefix
snap(){
    local tag=$1
    shift
    python3 mouse.py "$vm" "$@"
    sleep 1
    magick "$vm/screen.ppm" "$out-$tag.png"
}
snap blank wait1
python3 keys.py "$vm" $'21\n' 4
python3 keys.py "$vm" $'=A1*2\n' 5
snap formula 'sendkey ctrl-home' wait3
snap shortcut 'sendkey ctrl-minus' wait6
snap again 'sendkey esc' wait3 'sendkey ctrl-minus' wait4
snap scroll 'sendkey esc' wait3 'sendkey pgdn' wait4
snap back 'sendkey ctrl-home' wait3
snap saved 'sendkey ctrl-s' wait20
python3 mouse.py "$vm" 'sendkey ctrl-q' wait10
for n in {1..55}; do
    if grep -aq '^keys251 ' "$vm/serial.log"; then sleep 6; break; fi
    sleep 2
done
grep -aE '^(keys251 |ui251 |pending251 )' "$vm/serial.log" >"$out.log" || :
grep -c '^keys251 ' "$out.log" || :
RUN_PREFIX="$prefix-" bash ../ss2-ui32/collect32.sh "$vm" calc test
