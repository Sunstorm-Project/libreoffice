#!/bin/bash
set -euo pipefail
cd /out/media251
bash stream251.sh
bash tag251.sh
bash local251.sh
export SST251_LOCAL_CALLS=1 STRICT=1 SST251_TAG=1 SST251_STREAM=16
python3 desktop251.py libi18nlangtag.so libcomphelper.so
cd /tmp/desktop251-local
dest=$(mktemp -d /tmp/desktop251-local/lean.XXXXXX)
for p in lib/*.so* lib/soffice.bin; do
    f=${p##*/}
    [[ $f =~ (\.so(\.[0-9]+)*|^soffice.bin)$ ]] || continue
    case $f in
      libi18nlangtag.so) p=tags/$f ;;
      libcomphelper.so) p=stream16/$f ;;
    esac
    sparc-sun-solaris2.7-strip --strip-unneeded -o "$dest/$f" "$p"
done
cd "$dest"
readelf -V * > ../lean.versions
if grep SUNW ../lean.versions; then exit 1; fi
tar cf /out/media251/lean251.tar .
