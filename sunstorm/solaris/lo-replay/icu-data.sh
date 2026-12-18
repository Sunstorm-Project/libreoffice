#!/bin/bash
# Run in target ICU source after data/out/icudt78b.dat is converted by host icupkg.
set -eu
dat=data/out/icudt78b.dat
so=lib/libicudata.so.78.3
prefix=sparc-sun-solaris2.7
test "$(od -An -tx1 -j8 -N1 "$dat" | tr -d ' ')" = 01
test "$(stat -c %s "$dat")" = "$(stat -c %s data/out/tmp/icudt78b.dat)"
$prefix-objcopy --update-section .rodata="$dat" "$so" "$so.fixed"
$prefix-objcopy --dump-section .rodata=data/out/tmp/verify.dat "$so.fixed" data/out/tmp/check.so
cmp "$dat" data/out/tmp/verify.dat
$prefix-readelf -d "$so.fixed" |grep -F '[libicudata.so.78]'
$prefix-nm -D "$so.fixed" |grep ' R icudt78_dat$'
mv "$so.fixed" "$so"
