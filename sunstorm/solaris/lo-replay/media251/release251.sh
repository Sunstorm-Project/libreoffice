#!/bin/bash
set -eu
m=/out/media251
bash "$m/curl251.sh"
env -u STRICT python3 "$m/desktop251.py"
STRICT=1 python3 "$m/desktop251.py"
cd /tmp/desktop251/lib
dest=$(mktemp -d /tmp/desktop251/strip.XXXXXX)
for f in *.so* soffice.bin; do
    [[ $f =~ (\.so(\.[0-9]+)*|^soffice.bin)$ ]] || continue
    sparc-sun-solaris2.7-strip --strip-unneeded -o "$dest/$f" "$f"
done
cd "$dest"
readelf -V * > ../versions.txt
if grep SUNW ../versions.txt; then exit 1; fi
tar cf "$m/release251.tar" .
