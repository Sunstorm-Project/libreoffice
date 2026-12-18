#!/bin/bash
set -eu
cd /tmp/check
tmp=$(mktemp -d)
trap 'rm -f "$tmp/data" "$tmp/check.so"; rmdir "$tmp"' EXIT
sparc-sun-solaris2.7-objcopy --dump-section .rodata="$tmp/data" "${1:-instdir}/program/libicudata.so.78" "$tmp/check.so"
cmp "$tmp/data" workdir/UnpackedTarball/icu/source/data/out/icudt78b.dat
test "$(od -An -tx1 -j8 -N1 "$tmp/data" | tr -d ' ')" = 01
echo 'ICU SPARC data verified'
