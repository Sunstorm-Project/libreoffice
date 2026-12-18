#!/bin/bash
set -eu
cd "$(dirname "$0")/../ss2-16"
prefix=${RUN_PREFIX:-}
case "$prefix" in *[!a-zA-Z0-9_-]*) exit 2;; esac
vm=$1
app=$2
out=../ss2-ui32
snap(){
    python3 mouse.py "$vm" wait1
    sleep 1
    magick "$vm/screen.ppm" "$out/${prefix}strip-$app-$1.png"
}
send(){ python3 mouse.py "$vm" "sendkey $1" "wait$2"; }
case "$app" in
 writer)
    python3 keys.py "$vm" 'Sunstorm SS2' 2
    send ctrl-ret 12
    python3 keys.py "$vm" 'Second page' 3
    send ctrl-home 12
    ;;
 calc)
    python3 keys.py "$vm" $'21\n' 2
    python3 keys.py "$vm" $'=A1*2\n' 3
    ;;
 *) exit 2 ;;
esac
snap start
send pgdn 12
snap scroll
send ctrl-home 12
snap back
send ctrl-s 35
snap saved
magick "$vm/screen.ppm" -resize 150% png:- | tesseract stdin stdout --psm 6 2>/dev/null|head -14
