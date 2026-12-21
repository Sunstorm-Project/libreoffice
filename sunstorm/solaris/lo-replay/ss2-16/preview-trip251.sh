#!/bin/bash
# Run in a fresh, focused CDE terminal with the verified fixture installed on UFS.
set -euo pipefail
umask 077
vm=$1
out=$2
m=$MEDIA251
mkdir "$out"
grep -qx ram_MiB=64 "$vm/test-mode.txt"
grep -qx role=ui-development "$vm/test-mode.txt"
grep -qx disk_bytes_per_second=4194304 "$vm/test-mode.txt"
send(){ python3 keys.py "$vm" "$1" 2; }
capture(){
    python3 mouse.py "$vm" wait6
    sleep 1
    magick "$vm/screen.ppm" "$out/$1.png"
    echo "captured $1"
}
offset=$(wc -c <"$vm/serial.log")
log(){ tail -c "+$((offset+1))" "$vm/serial.log" >"$out/session.log"; }
send $'cd /var/tmp; umask 077; mount -F lofs -o ro /export/home/lo37 /mnt\n'
send $'/usr/sbin/prtconf | grep Memory >/dev/cua/a; /usr/openwin/bin/xdpyinfo | grep depth >/dev/cua/a\n'
log
grep -E '^Memory size: +64 +Megabytes' "$out/session.log"
grep 'depth of root window: *8 planes' "$out/session.log"
send $'cp /mnt/pages.odg draw.odg && chmod 600 draw.odg && echo copied251 >/dev/cua/a\n'
log
grep '^copied251' "$out/session.log"
send $'SST251_PREVIEW_TRACE=1 /bin/ksh /mnt/exercise251.sh draw reopen && echo closed251 >/dev/cua/a || echo error251 >/dev/cua/a\n'
sleep 15
for ((i=0;i<60;i++)); do
    log
    if grep -aqE '^(error251|failed251|closed251)' "$out/session.log"; then
        send $'tail -30 lo251.*/log >/dev/cua/a\n'
        log
        tail -35 "$out/session.log"
        exit 3
    fi
    python3 mouse.py "$vm" wait2
    tesseract "$vm/screen.ppm" stdout --psm 6 2>/dev/null >"$out/start.ocr"
    if grep -Eiq 'Page.*Shape|LibreOfficeDev Draw' "$out/start.ocr"; then break; fi
done
grep -Eiq 'Page.*Shape|LibreOfficeDev Draw' "$out/start.ocr"
capture first
step(){
    local key=$1 n=$2 name=$3
    local args=()
    for ((i=0;i<n;i++));do args+=("sendkey $key" wait0.65);done
    python3 mouse.py "$vm" "${args[@]}"
    capture "$name"
}
step pgdn 7 out8
step pgdn 8 out16
step pgdn 8 last
step pgup 8 back16
step pgup 8 back8
step pgup 7 return
python3 mouse.py "$vm" 'sendkey ctrl-q' wait3
for ((i=0;i<90;i++)); do
    log
    if grep -aqE '^(error251|failed251)' "$out/session.log";then exit 4;fi
    if grep -aq '^closed251' "$out/session.log";then break;fi
    sleep 2
done
grep -a '^closed251' "$out/session.log"
send $'uuencode lo251.*/log preview.log >/dev/cua/a && echo traced251 >/dev/cua/a\n'
for ((i=0;i<90;i++));do
    log
    if grep -aq '^traced251' "$out/session.log";then break;fi
    sleep 2
done
grep -a '^traced251' "$out/session.log"
python3 "$m/metrics251.py" "$out/session.log" draw-again.txt "$out/process.txt"
python3 - "$m" "$out" <<'PY'
from pathlib import Path
import runpy,sys
m,out=map(Path,sys.argv[1:])
decode=runpy.run_path(str(m/'verify-saved.py'))['decode']
lines=(out/'session.log').read_bytes().splitlines()
i,=[i for i,s in enumerate(lines) if s.startswith(b'begin ') and s.endswith(b' preview.log')]
data=b''.join(decode(s) for s in lines[i+1:lines.index(b'end',i)] if s)
(out/'preview.log').write_bytes(data)
PY
python3 "$m/preview-report251.py" "$out/preview.log"
python3 "$m/check-preview-roundtrip251.py" "$out/preview.log" --indexed
python3 "$m/../ss2-16/check-preview-pixels251.py" --roundtrip "$out"
