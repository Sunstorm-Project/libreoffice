#!/bin/bash
set -eu
cd "$(dirname "$0")/../ss2-16"
vm=$1
app=$2
out=../ss2-ui64
snap(){
    python3 mouse.py "$vm" wait1
    sleep 1
    magick "$vm/screen.ppm" "$out/strip-$app-$1.png"
}
send(){ python3 mouse.py "$vm" "sendkey $1" "wait$2"; }
case "$app" in
 writer)
    python3 keys.py "$vm" 'Sunstorm SS2' 2
    send ctrl-ret 3
    python3 keys.py "$vm" 'Second page' 3
    send ctrl-home 5
    ;;
 calc)
    python3 keys.py "$vm" $'21\n' 2
    python3 keys.py "$vm" $'=A1*2\n' 3
    ;;
 *) exit 2 ;;
esac
snap start
send pgdn 4
snap scroll
send ctrl-home 4
snap back
send ctrl-s 15
snap saved
magick "$vm/screen.ppm" -resize 150% png:- | tesseract stdin stdout --psm 6 2>/dev/null|head -14
