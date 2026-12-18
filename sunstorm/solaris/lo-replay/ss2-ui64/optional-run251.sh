#!/bin/bash
set -eu
cd "$(dirname "$0")/../ss2-16"
vm=$1
mode=$2
if test "$mode" = unused; then
    offset=0
else
    offset=$(python3 -c 'from pathlib import Path; import sys; print(len(Path(sys.argv[1]).read_bytes().splitlines()))' "$vm/serial.log")
    path=$(python3 ../ss2-ui64/optional-check251.py path "$mode")
    for i in 1 2 3 4; do python3 mouse.py "$vm" "sendkey alt-tab" wait2; sleep 1; if python3 -c 'from PIL import Image;import sys;im=Image.open(sys.argv[1]);assert any(im.getpixel((112,y))==(178,77,122) and im.getpixel((570,y))==(178,77,122) and im.getpixel((900,y))!=(178,77,122) for y in (35,60))' "$vm/screen.ppm" 2>/dev/null;then found=yes; break; fi; done
    test "${found:-no}" = yes
    python3 keys.py "$vm" "env SST251_TEST_TREE=$path /bin/ksh /mnt/exercise251.sh writer"$'\n' 2
    sleep 54
fi
python3 mouse.py "$vm" wait1
sleep 1
magick "$vm/screen.ppm" -resize 140% png:-|tesseract stdin stdout --psm 6 2>/dev/null |grep -iE 'blank.odt|Writer' || exit 1
magick "$vm/screen.ppm" "../ss2-ui64/optional-$mode.png"
python3 mouse.py "$vm" 'sendkey ctrl-q' wait16
python3 ../media251/metrics251.py "$vm/serial.log" writer-test.txt "../ss2-ui64/optional-$mode.txt"
cd ../ss2-ui64
python3 optional-check251.py "$mode" "$vm/serial.log" "$offset"
