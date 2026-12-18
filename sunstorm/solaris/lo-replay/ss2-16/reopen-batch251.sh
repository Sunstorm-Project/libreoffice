#!/bin/bash
# Run after exercise251.sh test mode has written each document on the same guest.
set -eu
vm=$1
prefix=$2
shift 2
case "$prefix" in ''|*[!a-zA-Z0-9_-]*) exit 2;; esac
snap(){
    python3 mouse.py "$vm" wait1
    sleep 1
}
for app in "$@"; do
    case "$app" in writer|calc|draw) ;; *) exit 2;; esac
    if test "${RESUME251:-}" != "$app"; then
    found=no
    for i in 1 2 3 4; do python3 mouse.py "$vm" "sendkey alt-tab" wait2; sleep 1; if python3 -c 'from PIL import Image;import sys;im=Image.open(sys.argv[1]);assert any(im.getpixel((112,y))==(178,77,122) and im.getpixel((570,y))==(178,77,122) and im.getpixel((900,y))!=(178,77,122) for y in (35,60))' "$vm/screen.ppm" 2>/dev/null;then found=yes; break; fi; done
    test "$found" = yes || exit 3
    python3 keys.py "$vm" "SST251_LINGU_DEMAND=1 /bin/ksh /mnt/exercise251.sh $app reopen
" 2
    sleep 55
    fi
    found=no
    for attempt in {1..22}; do
        snap
        if magick "$vm/screen.ppm" -resize 140% png:- | tesseract stdin stdout --psm 6 2>/dev/null |grep -iq "$app"; then
            found=yes
            break
        fi
        sleep 4
    done
    test "$found" = yes || exit 4
    python3 settle251.py "$vm" "$app-reopen" 180
    out="../ss2-ui64/${prefix}$app-reopen"
    magick "$vm/screen.ppm" "$out.png"
    if test "$app" = writer; then
        python3 mouse.py "$vm" "sendkey ctrl-end" wait6
        python3 settle251.py "$vm" "$app-end" 120
        magick "$vm/screen.ppm" "$out-end.png"
    fi
    python3 mouse.py "$vm" "sendkey ctrl-q" wait5
    for n in {1..70}; do
        if grep -q " $app-again.txt" "$vm/serial.log"; then sleep 6; break; fi
        sleep 3
    done
    RUN_PREFIX="$prefix" bash ../ss2-ui32/collect32.sh "$vm" "$app" again
done
