#!/bin/bash
# Only run with DIRECT_TEST251 on a private Writer scratch document.
set -eu
vm=$1
prefix=$2
case "$prefix" in d1|''|*[!a-zA-Z0-9_-]*) exit 2;; esac
i=0
for title in 'Default No' 'Default Cancel' Close Cancel Error 'Override Yes' 'Async OK' 'Async Escape'; do
    i=$((i+1))
    if test "$i" -lt "${START251:-1}"; then continue; fi
    img=../ss2-ui64/$prefix-direct-$i.png
    python3 mouse.py "$vm" wait1
    sleep 1
    magick "$vm/screen.ppm" "$img"
    # Reference captures are the manually inspected d1 run at 1152x900.
    # Mask the console pointer over the primary text. Check IDs separately.
    python3 - "$img" "../ss2-ui64/d1-direct-$i.png" <<'CHECK'
import sys
from PIL import Image,ImageChops
def crop(path):
    with Image.open(path) as im:
        assert im.size==(1152,900)
        result=im.convert('RGB').crop((450,410,700,585))
        result.paste((0,0,0),(120,32,145,62))
        return result
assert ImageChops.difference(crop(sys.argv[1]),crop(sys.argv[2])).getbbox() is None,sys.argv[1]
CHECK
    key=ret
    if test "$i" = 8; then key=esc; fi
    python3 mouse.py "$vm" "sendkey $key" wait3
done
