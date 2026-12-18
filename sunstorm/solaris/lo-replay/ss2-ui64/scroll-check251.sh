#!/bin/bash
set -eu
cd "$(dirname "$0")/../ss2-16"
vm=$1
app=$2
mode=$3
tag=$app-$mode
out=../ss2-ui64
prefix=${RUN_PREFIX:-}
case "$prefix" in *[!a-zA-Z0-9_-]*) exit 2;; esac
snap(){
    python3 mouse.py "$vm" wait1; sleep 1
    magick "$vm/screen.ppm" "$out/${prefix}scroll-$tag-$1.png"
}
snap start
magick "$vm/screen.ppm" -resize 140% png:- | tesseract stdin stdout --psm 6 2>/dev/null|grep -Ei "$app|odt|ods|LibreOffice|Cale" || exit 1
python3 mouse.py "$vm" 'sendkey pgdn' wait9
snap down
python3 mouse.py "$vm" 'sendkey ctrl-home' wait9
snap back
python3 mouse.py "$vm" 'sendkey ctrl-q' wait14
python3 ../media251/metrics251.py "$vm/serial.log" "$tag.txt" "$out/${prefix}scroll-$tag.txt"
python3 - "$vm/serial.log" "$tag" "$prefix" <<'PY'
import runpy,sys
from pathlib import Path
lines=Path(sys.argv[1]).read_bytes().splitlines()
i=max(i for i,x in enumerate(lines) if x.endswith((' '+sys.argv[2]+'.log').encode()))
decode=runpy.run_path('../media251/verify-saved.py')['decode']
b=b''.join(decode(l) for l in lines[i+1:lines.index(b'end',i)] if l)
Path('../ss2-ui64/'+sys.argv[3]+'scroll-'+sys.argv[2]+'.log').write_bytes(b)
print(b.decode()[-350:])
PY
