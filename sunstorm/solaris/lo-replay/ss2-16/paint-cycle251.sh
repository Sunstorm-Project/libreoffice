#!/bin/bash
# Run after the normal paired suite on an isolated private UFS overlay.
# The test slot /mnt/strip-calc.ods contains paint-sheet251.py output.
set -euo pipefail
vm=$1
here=$(cd "$(dirname "$0")" && pwd)
out="$vm/paint-calc"
mkdir "$out"
ln -s "$vm/monitor" "$out/monitor"
ln -s "$vm/test-mode.txt" "$out/test-mode.txt"
start=$(wc -c <"$vm/serial.log")
python3 "$here/keys.py" "$vm" $'cd /var/tmp; cp /mnt/strip-calc.ods paint.ods && chmod 600 paint.ods\n' 3
# Use office-run directly to keep the saved Calc benchmark document intact.
python3 "$here/keys.py" "$vm" $'SST251_XSCROLL=1 PIPE251=1 SST251_SAMPLE_1S=1 SST251_PROFILE_MODE=fresh SST251_PAINT_BANDS=1 SST251_LINGU_DEMAND=1 SST251_PREVIEW_DISK=1 /bin/ksh /mnt/office-run.sh reopen /var/tmp/paint.ods && echo paintdone >/dev/cua/a\n' 35
capture(){
    python3 "$here/symbol-io251.py" "$out" "$1" 1200
    python3 "$here/mouse.py" "$vm" wait1
    magick "$vm/screen.ppm" "$out/$1.png"
}
capture open
magick "$out/open.png" -crop 1110x125+5+0 -resize 160% png:- |
    tesseract stdin stdout --psm 6 2>/dev/null >"$out/open.ocr"
grep -Eiq 'paint.ods|LibreOfficeDev Calc|Sheet.*Data' "$out/open.ocr"
python3 "$here/mouse.py" "$vm" 'sendkey pgdn' wait2
capture down
python3 "$here/mouse.py" "$vm" 'sendkey ctrl-home' wait2
capture back
python3 "$here/mouse.py" "$vm" 'sendkey ctrl-q' wait2
for n in {1..300}; do
    tail -c "+$((start+1))" "$vm/serial.log" >"$out/session.log"
    if grep -aq '^paintdone' "$out/session.log"; then break; fi
    sleep 3
done
grep -aq '^paintdone' "$out/session.log"
python3 - "$out" <<'PY'
from pathlib import Path
from PIL import Image,ImageChops
import sys
def area(name):
    with Image.open(Path(sys.argv[1])/(name+'.png')) as im:
        assert im.size==(1152,900)
        return im.convert('RGB').crop((50,180,285,810))
first=area('open')
if ImageChops.difference(first,area('back')).getbbox():
    raise ValueError('first page did not return intact')
if not ImageChops.difference(first,area('down')).getbbox():
    raise ValueError('scroll capture unchanged')
PY
