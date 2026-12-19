#!/bin/bash
# Private development overlay, CDE terminal focused in /var/tmp, /mnt staged.
# Run one application at a time. Never accept an old serial transfer.
set -euo pipefail
vm=$1
app=$2
here=$(cd "$(dirname "$0")" && pwd)
media="$here/../media251"
test -S "$vm/monitor"
grep -qx 'role=ui-development' "$vm/test-mode.txt"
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
start=$(wc -c <"$vm/serial.log")
arg=
if test "$app" = draw; then
    type_guest $'cp /mnt/pages.odg draw.odg; chmod 600 draw.odg\n' 2
    arg=reopen
fi
type_guest "SST251_MENU_TRACE=1 SST251_DIALOG_TRACE=1 SST251_PAINT_BANDS=1 SST251_LINGU_DEMAND=1 SST251_PREVIEW_DISK=1 /bin/ksh /mnt/exercise251.sh $app $arg; ls -td lo251.*/log | head -1 | xargs tail -65 >/dev/cua/a; echo menuend$app >/dev/cua/a
" 4
for n in {1..60}; do
    python3 "$here/mouse.py" "$vm" wait4
    magick "$vm/screen.ppm" -crop 1110x125+5+0 -resize 160% png:- | tesseract stdin stdout --psm 6 2>/dev/null >"$out/open.ocr"
    if grep -Eiq "$title" "$out/open.ocr"; then break; fi
done
grep -Eiq "$title" "$out/open.ocr"
python3 "$here/mouse.py" "$vm" wait15
snap open
case "$app" in
    writer) type_guest 'Sunstorm SS2' 4;;
    calc) type_guest $'21\n' 3; type_guest $'=A1*2\n' 5;;
    draw) key tab 2; key f2 3; key ctrl-a 2; type_guest 'Sunstorm SS2' 5; key esc 2; key esc 2;;
esac
snap edit
for phase in first repeat; do
    key alt-e 4
    snap "$phase"
    key esc 2
done
if test "$app" = writer; then
    key ctrl-g 6
    snap page
    # The centered pointer covers the right edge of the numeric field.
    python3 "$here/mouse.py" "$vm" 'mouse_move 90 60' wait1
    snap page-selected
    key right 1
    snap page-caret
    key ctrl-a 1
    type_guest '1' 2
    snap page-typed
    key esc 3
fi
key ctrl-s 12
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
