#!/bin/bash
# Development guest, private exercise profile, Writer spelling dialog already open.
set -eu
vm=$1
prefix=$2
shift 2
case "$prefix" in ''|*[!a-zA-Z0-9_-]*) exit 2;; esac
snap(){
    python3 mouse.py "$vm" wait1
    sleep 1
    magick "$vm/screen.ppm" "$out-$1.png"
}
key(){ python3 mouse.py "$vm" "sendkey $1" "wait$2"; }
for app in "$@"; do
    case "$app" in writer|calc|draw) ;; *) exit 2;; esac
    out=../ss2-ui64/${prefix}$app
    if test "$app" != writer && test "${RESUME251:-}" != "$app"; then
        found=no
        for i in 1 2 3 4; do python3 mouse.py "$vm" "sendkey alt-tab" wait2; sleep 1; if python3 -c 'from PIL import Image;import sys;im=Image.open(sys.argv[1]);assert any(im.getpixel((112,y))==(178,77,122) and im.getpixel((570,y))==(178,77,122) and im.getpixel((900,y))!=(178,77,122) for y in (35,60))' "$vm/screen.ppm" 2>/dev/null;then found=yes; break; fi; done
        test "$found" = yes || exit 3
        python3 keys.py "$vm" "SST251_LINGU_DEMAND=1 /bin/ksh /mnt/exercise251.sh $app
" 2
        sleep 75
    fi
    snap open
    if test "$app" != writer; then
        magick "$vm/screen.ppm" -resize 140% png:- | tesseract stdin stdout --psm 6 2>/dev/null |grep -Eiq "$app|blank.od[sg]" || exit 4
    fi
    case "$app" in
    writer)
        key alt-r 8
        snap corrected
        key ret 2
        key esc 3
        key ctrl-end 4
        key ctrl-s 11
        snap saved
        key ctrl-home 4
        key f7 7
        snap repeat
        key alt-f4 3
        key esc 3
        ;;
    calc)
        python3 keys.py "$vm" $'21\n' 4
        python3 keys.py "$vm" $'=A1*2\n' 5
        snap formula
        key pgdn 4
        snap down
        key ctrl-home 4
        key ctrl-s 15
        snap saved
        ;;
    draw)
        key ctrl-h 7
        python3 keys.py "$vm" 'Sunstorm SS2' 2
        key ctrl-a 1
        key ctrl-c 2
        key esc 2
        key ctrl-v 8
        key esc 2
        key kp_add 5
        snap zoom
        for k in kp_2 kp_8; do
            python3 mouse.py "$vm" "sendkey $k" wait0.4 "sendkey $k" wait0.4 "sendkey $k" wait5
            snap "$k"
        done
        python3 ../ss2-ui32/check-draw-scroll.py "$out-zoom.png" "$out-kp_2.png" "$out-kp_8.png"
        key ctrl-s 15
        snap saved
        ;;
    esac
    key ctrl-q 9
    for n in {1..25}; do
        if grep -q " $app-test.txt" "$vm/serial.log"; then sleep 4; break; fi
        sleep 3
    done
    RUN_PREFIX="$prefix" bash ../ss2-ui32/collect32.sh "$vm" "$app" test
    grep -E '^(pending251 |ui251 |tree251 )' "$vm/serial.log" >"../ss2-ui64/${prefix}trees.log" || :
done
