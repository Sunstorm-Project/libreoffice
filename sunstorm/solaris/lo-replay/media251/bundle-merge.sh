#!/bin/bash
set -euo pipefail
cd /out/media251
python3 checkmerge.py
stage=$(mktemp -d /tmp/desktop251-local/packed.XXXXXX)
tar xf lean251.tar -C "$stage"
variant=merge
if test "${SST251_HIDE:-0}" = 1; then variant=hidden; fi
if test "${SST251_DEPTH8:-0}" = 1; then variant=depth8; fi
if test "${SST251_ORDER:-0}" = 1; then variant=ordered; fi
if test "${SST251_NATIVE:-0}" = 1; then
    variant=native
    if test "${SST251_HIDE:-0}" = 1; then variant=native-hidden; fi
    if test "${SST251_ORDER:-0}" = 1; then variant=native-ordered; fi
fi
if test "${SST251_PRIVATE_TYPES:-0}" = 1; then variant=native-types; fi
cd /tmp/desktop251-local/"$variant"
while read -r f; do
    test -f "$stage/$f"
    sparc-sun-solaris2.7-strip --strip-unneeded -o "$stage/$f" "$f"
done <members
if test "${SST251_NATIVE:-0}" = 1; then
    cp /out/media251/cde-cui.so "$stage/libcuilo.so"
    cp /out/media251/libsstpngwrite.so "$stage/libsstpngwrite.so"
    cp /out/media251/native-gen.so "$stage/libvclplug_genlo.so"
fi
cd "$stage"
tar cf "/out/media251/${variant}251.tar" .
