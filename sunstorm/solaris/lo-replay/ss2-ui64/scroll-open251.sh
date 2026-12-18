#!/bin/bash
set -eu
cd "$(dirname "$0")/../ss2-16"
vm=$1
for i in 1 2 3 4; do python3 mouse.py "$vm" "sendkey alt-tab" wait2; sleep 1; if python3 -c 'from PIL import Image;import sys;im=Image.open(sys.argv[1]);assert any(im.getpixel((112,y))==(178,77,122) and im.getpixel((570,y))==(178,77,122) and im.getpixel((900,y))!=(178,77,122) for y in (35,60))' "$vm/screen.ppm" 2>/dev/null;then echo terminal; found=yes; break; fi; done
test "${found:-no}" = yes
python3 keys.py "$vm" "/bin/ksh /mnt/scroll251.sh $2 $3"$'\n' 2
sleep 80
bash ../ss2-ui64/scroll-check251.sh "$vm" "$2" "$3"
