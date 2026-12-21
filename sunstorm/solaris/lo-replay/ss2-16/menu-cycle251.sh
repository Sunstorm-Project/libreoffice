#!/bin/bash
# Private development overlay, CDE terminal focused in /var/tmp, /mnt staged.
# Run one application at a time. Never accept an old serial transfer.
set -euo pipefail
vm=$1
app=$2
here=$(cd "$(dirname "$0")" && pwd)
media="$here/../media251"
test -S "$vm/monitor"
measure=${SST251_MENU_MEASURE:-0}
case "$measure" in
    0) grep -qx 'role=ui-development' "$vm/test-mode.txt";;
    1) grep -qx 'role=qualification' "$vm/test-mode.txt"
       grep -qx 'ram_MiB=16' "$vm/test-mode.txt"
       grep -qx 'disk_bytes_per_second=4194304' "$vm/test-mode.txt";;
    *) exit 2;;
esac
case "$app" in
    writer) ext=odt; title='Styles.*Table|LibreOfficeDev Writer';;
    calc) ext=ods; title='Sheet.*Data|LibreOfficeDev Calc';;
    draw) ext=odg; title='Page.*Shape|LibreOfficeDev Draw';;
    *) exit 2;;
esac
out=$(mktemp -d "$vm/$app-menu.XXXXXX")
echo "$out"
type_guest(){ python3 "$here/keys.py" "$vm" "$1" "$2"; }
key(){ python3 "$here/mouse.py" "$vm" "sendkey $1" "wait$2"; }
snap(){ magick "$vm/screen.ppm" "$out/$1.png"; }
settle(){
    if test "$measure" = 1; then
        python3 "$here/symbol-io251.py" "$vm" "$app-menu-$1" 1200
        python3 "$here/mouse.py" "$vm" wait1
    fi
}
start=$(wc -c <"$vm/serial.log")
if test "$measure" = 1; then
    type_guest $'/usr/sbin/prtconf | grep Memory >/dev/cua/a\n' 2
    type_guest $'/usr/openwin/bin/xdpyinfo | grep depth >/dev/cua/a\n' 3
    tail -c "+$((start+1))" "$vm/serial.log" >"$out/depth.txt"
    grep -Ei '^Memory size: +16 +Megabytes' "$out/depth.txt"
    grep 'depth of root window: *8 planes' "$out/depth.txt"
fi
arg=
if test "$app" = draw; then
    type_guest $'cp /mnt/pages.odg draw.odg; chmod 600 draw.odg\n' 2
    arg=reopen
fi
type_guest "SST251_MENU_TRACE=1 SST251_DIALOG_TRACE=1 SST251_PAINT_BANDS=1 SST251_LINGU_DEMAND=1 SST251_PREVIEW_DISK=1 /bin/ksh /mnt/exercise251.sh $app $arg; ls -td lo251.*/log | head -1 | xargs grep rows= >/dev/cua/a; echo menuend$app >/dev/cua/a
" 4
for n in {1..60}; do
    python3 "$here/mouse.py" "$vm" wait4
    magick "$vm/screen.ppm" -crop 1110x125+5+0 -resize 160% png:- | tesseract stdin stdout --psm 6 2>/dev/null >"$out/open.ocr"
    if grep -Eiq "$title" "$out/open.ocr"; then break; fi
done
grep -Eiq "$title" "$out/open.ocr"
python3 "$here/mouse.py" "$vm" wait15
settle open
snap open
case "$app" in
    writer) type_guest 'Sunstorm SS2' 4;;
    calc) type_guest $'21\n' 3; settle cell; type_guest $'=A1*2\n' 5;;
    draw) key tab 2; key f2 3; settle select; key ctrl-a 2; type_guest 'Sunstorm SS2' 5; key esc 2; key esc 2;;
esac
settle edit
snap edit
for phase in first repeat; do
    if test "$measure" = 1; then
        python3 "$here/measure-menu251.py" "$vm" "$out" "$phase"
        settle "$phase"
        python3 "$here/measure-menu251.py" "$vm" "$out" "$phase-close"
        settle "$phase-close"
        continue
    fi
    key alt-e 2
    # Wait for an actual open menu. Send the accelerator exactly once.
    python3 "$here/check-menu-cycle251.py" --wait "$vm" "$out"
    snap "$phase"
    key esc 2
done
if test "$app" = writer; then
    key ctrl-g 6
    settle page
    snap page
    # Preserve the initial selection before testing keyboard traversal.
    snap page-selected
    key right 1
    snap page-caret
    key backspace 1
    snap page-empty
    type_guest '1' 2
    snap page-typed
    key esc 3
    settle page-close
fi
key ctrl-s 12
settle save
snap save
key ctrl-q 5
for n in {1..80}; do
    tail -c "+$((start+1))" "$vm/serial.log" >"$out/serial"
    if grep -aq "^menuend$app" "$out/serial"; then break; fi
    sleep 3
done
grep -aq "^menuend$app" "$out/serial"
sample=test
if test "$app" = draw; then
    sample=again
    type_guest $'uuencode draw.odg saved.odg >/dev/cua/a\n' 6
    tail -c "+$((start+1))" "$vm/serial.log" >"$out/serial"
fi
python3 "$media/verify-saved.py" "$out/serial" "$out/saved.$ext"
python3 "$media/metrics251.py" "$out/serial" "$app-$sample.txt" "$out/samples"
python3 "$here/check-menu-cycle251.py" "$out/serial"
if test "$app" = writer; then
    python3 "$here/check-page251.py" "$out"
fi
