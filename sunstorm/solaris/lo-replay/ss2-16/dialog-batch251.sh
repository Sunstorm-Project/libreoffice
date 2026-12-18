#!/bin/bash
# Only for a private boot with exercise251 scratch files. First Writer prompt open.
set -eu
vm=$1
prefix=$2
shift 2
env251=
trace251=dialog251
if test "${NATIVE_WELD251:-}" = 1; then
    env251=SST251_NATIVE_WELD=1
    trace251=weld251
fi
case "$prefix" in ''|*[!a-zA-Z0-9_-]*) exit 2;; esac
key(){ python3 mouse.py "$vm" "sendkey $1" "wait$2"; }
snap(){
    python3 mouse.py "$vm" wait1
    sleep 1
    magick "$vm/screen.ppm" "$out-$1.png"
}
for app in "$@"; do
    case "$app" in writer|calc|draw) ;; *) exit 2;; esac
    out=../ss2-ui64/${prefix}$app
    if test "$app" != writer && test "${RESUME251:-}" != "$app"; then
        found=no
        for i in 1 2 3 4; do
            key alt-tab 2
            sleep 1
            if python3 -c 'from PIL import Image;import sys;im=Image.open(sys.argv[1]);assert any(im.getpixel((112,y))==(178,77,122) and im.getpixel((570,y))==(178,77,122) and im.getpixel((900,y))!=(178,77,122) for y in (35,60))' "$vm/screen.ppm" 2>/dev/null;then found=yes; break; fi
        done
        test "$found" = yes || exit 3
        python3 keys.py "$vm" "$env251 SST251_DIALOG_TRACE=1 SST251_LINGU_DEMAND=1 /bin/ksh /mnt/exercise251.sh $app; grep $trace251 lo251.*/log >/dev/cua/a
" 2
        sleep 80
        snap open
        magick "$vm/screen.ppm" -resize 140% png:- | tesseract stdin stdout --psm 6 2>/dev/null |grep -Eiq "$app|blank.od[sg]" || exit 4
        if test "$app" = calc; then
            python3 keys.py "$vm" $'21\n' 4
            python3 keys.py "$vm" $'=A1*2\n' 5
        else
            key ctrl-h 7
            python3 keys.py "$vm" 'Sunstorm SS2' 2
            key ctrl-a 1
            key ctrl-c 2
            key esc 2
            key ctrl-v 8
            key esc 2
        fi
        key ctrl-q 10
    fi
    snap query
    key esc 5
    snap cancel
    magick "$vm/screen.ppm" -resize 140% png:- | tesseract stdin stdout --psm 6 2>/dev/null |grep -Eiq "$app|blank.od[tsg]" || exit 5
    key ctrl-q 7
    snap repeat
    key ret 15
    for n in {1..35}; do
        if grep -q " $app-test.txt" "$vm/serial.log"; then sleep 5; break; fi
        sleep 3
    done
    grep -a '^dialog251 ' "$vm/serial.log" > "$out.log" || :
    tail -5 "$out.log"
    RUN_PREFIX="$prefix" bash ../ss2-ui32/collect32.sh "$vm" "$app" test
done
