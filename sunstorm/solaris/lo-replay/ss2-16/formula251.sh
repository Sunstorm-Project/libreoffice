#!/bin/bash
# Private GX guest on a fresh blank sheet. Start the lazy and eager runs separately.
set -eu
vm=$1
tag=$2
case $tag in ''|*[!a-zA-Z0-9_-]*) exit 2;; esac
out=../ss2-ui64/$tag
snap(){
    local part=$1
    shift
    python3 mouse.py "$vm" "$@" wait3
    sleep 1
    magick "$vm/screen.ppm" "$out-$part.png"
}
offset=$(wc -c <"$vm/serial.log")
snap blank wait1
python3 keys.py "$vm" $'21\n' 3
snap number wait1
python3 keys.py "$vm" $'=A1*2\n' 5
snap simple wait1
for cell in 1 2; do
    python3 keys.py "$vm" '=SUM' 3
    snap name$cell wait1
    snap hint$cell 'sendkey shift-9'
    python3 keys.py "$vm" "A$cell" 2
    snap result$cell 'sendkey shift-0' wait1 'sendkey ret' wait4
done
if [[ ${DATE251:-0} == 1 ]]; then
    for value in 'February 29 2024' 'Mar 1 2024' '=A6-A5' 'Monday' 'Marching'; do
        python3 keys.py "$vm" "$value"$'\n' 6
    done
    snap dates wait2
fi
snap saved 'sendkey ctrl-s' wait18
python3 mouse.py "$vm" 'sendkey ctrl-q' wait9
for i in {1..55}; do
    if tail -c "+$((offset+1))" "$vm/serial.log" |grep -aq 'formula251 names='; then sleep 3; break; fi
    sleep 2
done
tail -c "+$((offset+1))" "$vm/serial.log" | tr -d '\r' |sed -n 's/^[^:]*:formula251 /formula251 /; /^formula251 /p' >"$out.log"
cat "$out.log"
RUN_PREFIX="$tag-" bash ../ss2-ui32/collect32.sh "$vm" calc test
python3 check-formula251.py "$tag"
if [[ ${DATE251:-0} == 1 ]]; then
    python3 check-formula251.py "$tag" --dates
fi
