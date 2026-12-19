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
# Older private overlays used a padded ZIP comment. If the staging
# fixture is available, derive its directory end and copy without comment.
if [[ -f "$vm/paint-source.ods" ]]; then
    bytes=$(python3 - "$vm/paint-source.ods" <<'CHECK'
from pathlib import Path
from io import BytesIO
import sys, zipfile
data = Path(sys.argv[1]).read_bytes()
with zipfile.ZipFile(BytesIO(data)) as source:
    end = len(data)-len(source.comment)-2
    with zipfile.ZipFile(BytesIO(data[:end]+bytes(2))) as compact:
        if compact.comment or compact.namelist()!=source.namelist() or any(
                compact.read(k)!=source.read(k) for k in source.namelist()):
            raise ValueError('unexpected fixture layout')
    print(end)
CHECK
)
    python3 "$here/keys.py" "$vm" "cd /var/tmp; dd if=/mnt/strip-calc.ods of=paint.ods bs=1 count=$bytes && dd if=/dev/zero bs=1 count=2 >>paint.ods
" 4
else
    python3 "$here/keys.py" "$vm" $'cd /var/tmp; cp /mnt/strip-calc.ods paint.ods && chmod 600 paint.ods\n' 3
fi
# Use office-run directly to keep the saved Calc benchmark document intact.
python3 "$here/keys.py" "$vm" $'SST251_XSCROLL=1 PIPE251=1 SST251_SAMPLE_1S=1 SST251_PROFILE_MODE=fresh SST251_PAINT_BANDS=1 SST251_LINGU_DEMAND=1 SST251_PREVIEW_DISK=1 /bin/ksh /mnt/office-run.sh reopen /var/tmp/paint.ods && echo paintdone >/dev/cua/a\n' 35
capture(){
    if grep -qx 'role=ui-development' "$vm/test-mode.txt"; then
        sleep 12
    else
        grep -qx 'disk_bytes_per_second=4194304' "$vm/test-mode.txt"
        python3 "$here/symbol-io251.py" "$out" "$1" 1200
    fi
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
args=()
if [[ -d "$vm/paint-reference" ]]; then args=(--reference "$vm/paint-reference"); fi
python3 "$here/check-paint251.py" "$out" "${args[@]}"
