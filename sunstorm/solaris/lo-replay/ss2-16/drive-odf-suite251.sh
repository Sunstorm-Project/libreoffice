#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Untimed private guest only, with a focused CDE terminal and fresh /mnt.
set -euo pipefail
vm=${1:?absolute guest directory}
[[ $vm == /* && -S $vm/monitor && -f $vm/serial.log ]]
cd "$(dirname "$0")"
grep -qx ram_MiB=64 "$vm/test-mode.txt"
grep -qx role=ui-development "$vm/test-mode.txt"
grep -qx disk_bytes_per_second=4194304 "$vm/test-mode.txt"
out=$vm/fixtures251
mkdir "$out"
start=$(wc -c <"$vm/serial.log")
capture(){
    tail -c "+$((start+1))" "$vm/serial.log" >"$out/serial"
    if grep -aq '^fixture251 failed ' "$out/serial"; then
        grep -a '^fixture251 failed ' "$out/serial" >&2
        exit 1
    fi
}
type_text(){ python3 -IB keys.py "$vm" "$1" 2; }
key(){ python3 -IB mouse.py "$vm" "sendkey $1" wait2; }
wait_for(){
    for ((i=0;i<$2;i++)); do
        capture
        if grep -aFqx "$1" <(tr -d '\r' <"$out/serial"); then return; fi
        sleep 1
    done
    echo "Timeout waiting for $1" >&2
    exit 1
}
screen(){
    python3 -IB mouse.py "$vm" wait1
    magick "$vm/screen.ppm" "$out/$name-$1.png"
    magick "$out/$name-$1.png" -crop 1110x125+5+0 -resize 160% png:- |
        tesseract stdin stdout --psm 6 2>/dev/null >"$out/$name-$1.ocr"
    grep -Eiq "$menu" "$out/$name-$1.ocr"
}
type_text $'/usr/sbin/prtconf | grep Memory >/dev/cua/a\n'
type_text $'/usr/openwin/bin/xdpyinfo | grep depth >/dev/cua/a\n'
capture
grep -aEi '^Memory size: +64 +Megabytes' "$out/serial"
grep -a 'depth of root window: *8 planes' "$out/serial"
type_text $'cd /var/tmp && mount -F lofs -o ro /export/home/lo37 /mnt && echo mountedFixtures >/dev/cua/a\n'
wait_for mountedFixtures 30
for name in native features251.odt drawing251.od{t,s,g} streams251.od{t,s,g}; do
    type_text "/bin/ksh /mnt/checks251/run.sh $name"$'\n'
    wait_for "fixture251 begin $name" 30
    if [[ $name != native ]]; then
        case $name in
            *.odt) menu='Styles.*Table|LibreOfficeDev Writer' ;;
            *.ods) menu='Sheet.*Data|LibreOfficeDev Calc' ;;
            *.odg) menu='Page.*Shape|LibreOfficeDev Draw' ;;
        esac
        sleep 35
        for attempt in {1..25}; do
            capture
            if screen open; then break; fi
            sleep 3
        done
        grep -Eiq "$menu" "$out/$name-open.ocr"
        case $name in
            *.odt) key ctrl-home; type_text Edited251 ;;
            *.ods) key ctrl-home; type_text $'252\n'; key ctrl-home; type_text $'251.25\n' ;;
            *.odg) key tab; key right; key esc ;;
        esac
        key ctrl-s
        sleep 5
        screen save
        key ctrl-q
    fi
    wait_for "fixture251 done $name" 240
    sleep 2
done
python3 -IB odf-suite251.py verify "$out/serial" "$out/saved"
