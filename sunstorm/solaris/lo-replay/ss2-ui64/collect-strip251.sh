#!/bin/bash
set -eu
cd "$(dirname "$0")/../ss2-16"
vm=$1
app=$2
mode=$3
case "$app" in writer) ext=odt;; calc) ext=ods;; *) exit 2;; esac
if test "$mode" = test; then
    python3 ../media251/verify-saved.py "$vm/serial.log" "../ss2-ui64/strip-$app.$ext"
fi
python3 ../media251/metrics251.py "$vm/serial.log" "$app-$mode.txt" "../ss2-ui64/strip-$app-$mode.txt"
