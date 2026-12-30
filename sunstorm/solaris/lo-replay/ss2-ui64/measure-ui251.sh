#!/bin/bash
set -eu
cd "$(dirname "$0")/../ss2-16"
case "$1" in
 eager) mode=SST251_EAGER_UI=1 ;;
 lazy|large|bands|bounded|textread|textbands|core8|coreclean|copy8|copyclean|canvas|pages|stripcopy|strippad|strippix|resident|coremap|locality) mode= ;;
 *) exit 2;;
esac
tag=$1-1s
test -f "$2"
if pgrep -fl '^.*/qemu-system-sparc-ss2 -M'; then exit 2; fi
tmp=$(mktemp -d /private/tmp/lo-measure.XXXXXX)
SS2_ISO="$2" bash ../ss2-ui64/boot.sh >"$tmp/out" 2>"$tmp/err" &
pid=$!
cleanup() {
    if kill -0 "$pid" 2>/dev/null; then
        if test -S "${vm:-}/monitor"; then python3 mon.py "$vm" quit >/dev/null || true; fi
        sleep 1
        if kill -0 "$pid" 2>/dev/null; then kill "$pid"; fi
    fi
    wait "$pid" || true
}
trap cleanup EXIT
sleep 6
vm=$(head -1 "$tmp/out")
echo "$tag $vm"
test -S "$vm/monitor"
python3 mouse.py "$vm" wait1; sleep 1; magick "$vm/screen.ppm" -resize 135% png:-|tesseract stdin stdout --psm 6 2>/dev/null|grep 'installed' && python3 keys.py "$vm" $'b disk -r\n' 1 || exit 1
set -e
waitui(){ for i in {1..30}; do if ( python3 mouse.py "$vm" wait1; sleep 1; magick "$vm/screen.ppm" -resize 135% png:-|tesseract stdin stdout --psm 6 2>/dev/null )|grep -qi "$1"; then echo "$1"; return; fi; sleep 2; done; exit 1; }
waitui 'user name'
python3 keys.py "$vm" $'root\n' 1
waitui 'enter your password'
python3 lab-login.py "$vm"
for n in {1..35}; do python3 mouse.py "$vm" wait1; sleep 1; if magick "$vm/screen.ppm" -crop 1152x100+0+0 -resize 140% png:- | tesseract stdin stdout --psm 6 2>/dev/null |grep -Eqi 'Selected View|File Manager|Help Viewer'; then break; fi; sleep 2; done
sleep 5
for i in 1 2 3 4;do python3 mouse.py "$vm" wait1; sleep 1; if [[ $(magick "$vm/screen.ppm" -format '%[pixel:p{680,11}]' info:) == 'srgb(178,77,122)' ]]; then break;fi; python3 mouse.py "$vm" "sendkey alt-tab" wait2; done
python3 mouse.py "$vm" "sendkey ctrl-t" wait9
sleep 1
python3 -c 'from PIL import Image;import sys;im=Image.open(sys.argv[1]);assert any(im.getpixel((112,y))==(178,77,122) and im.getpixel((570,y))==(178,77,122) for y in (35,60))' "$vm/screen.ppm"
python3 keys.py "$vm" $'mount -F lofs -o ro /cdrom/cdrom0 /mnt; cd /var/tmp; umask 077\n' 2

python3 keys.py "$vm" "$mode SST251_SAMPLE_1S=1 SST251_UI_TRACE=1 PIPE251=1 /bin/ksh /mnt/office-run.sh fixture-draw &"$'\n' 2
sleep 66
python3 mouse.py "$vm" wait1; sleep 1
magick "$vm/screen.ppm" -crop 790x25+180+27 -scale 300% png:- | tesseract stdin stdout --psm 7 2>/dev/null
magick "$vm/screen.ppm" "../ss2-ui64/draw-$tag.png"
magick compare -metric AE ../ss2-ui64/draw-indexed.png "../ss2-ui64/draw-$tag.png" null: || echo 'check pixels'
for i in 1 2 3 4; do python3 mouse.py "$vm" "sendkey alt-tab" wait2; sleep 1; if python3 -c 'from PIL import Image;import sys;im=Image.open(sys.argv[1]);assert any(im.getpixel((112,y))==(178,77,122) and im.getpixel((570,y))==(178,77,122) and im.getpixel((900,y))!=(178,77,122) for y in (35,60))' "$vm/screen.ppm" 2>/dev/null;then echo terminal; found=yes; break; fi; done
test "${found:-no}" = yes
python3 keys.py "$vm" "uuencode /var/tmp/lo251.*/process.log $tag.txt > /dev/cua/a"$'\n' 6
python3 ../media251/metrics251.py "$vm/serial.log" "$tag.txt" "../ss2-ui64/$tag.txt"
python3 keys.py "$vm" $'cd /var/tmp/lo251.*; uuencode log menu.txt > /dev/cua/a\n' 5; python3 - "$vm/serial.log" "$tag" <<'PY'
import runpy,sys
d=open(sys.argv[1],'rb').read().splitlines()
i=max(i for i,l in enumerate(d) if l.endswith(b' menu.txt'))
dec=runpy.run_path('../media251/verify-saved.py')['decode']
b=b''.join(dec(x) for x in d[i+1:d.index(b'end',i)] if x)
from pathlib import Path
Path('../ss2-ui64/'+sys.argv[2]+'.log').write_bytes(b)
print('sections',b.count(b'ui251 org.'), 'Motif',b'Motif panel' in b)
assert b'Motif panel' in b and b'fatal:' not in b
rows=Path('../ss2-ui64/'+sys.argv[2]+'.txt').read_text().splitlines()[1:]
assert int(rows[-1].split()[0])-int(rows[0].split()[0])>=60
from PIL import Image,ImageChops
a,b=[Image.open('../ss2-ui64/draw-'+x+'.png').convert('RGB') for x in ['pages-1s' if sys.argv[2] in ('stripcopy-1s','strippad-1s','strippix-1s','resident-1s','coremap-1s','locality-1s') else 'indexed',sys.argv[2]]]
assert a.size==b.size
diff=ImageChops.difference(a,b).getbbox()
if sys.argv[2]=='pages-1s':
    assert diff and diff[0]>=30 and diff[2]<=200 and diff[1]>=130
else:
    assert not diff
PY
