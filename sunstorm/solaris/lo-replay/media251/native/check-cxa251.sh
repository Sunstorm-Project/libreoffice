#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
set -eu
here=$(cd "$(dirname "$0")" && pwd)
out=$(mktemp -d)
trap 'rm -f "$out/control" "$out/trial" "$out/before"; rmdir "$out"' EXIT
test "$#" = 1
original=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
build() {
    "${CC:-cc}" -std=c11 -O1 -Wall -Wextra -Werror -pthread \
        -fsanitize=address,undefined -fno-sanitize-recover=all \
        "-DHANDLERS=\"$1\"" "$here/check-cxa251.c" -o "$out/$2"
}
build "$original" control
status=0
"$out/control" volume >"$out/before" || status=$?
test "$status" = 42
grep -x 'first rejected registration 1025' "$out/before"
build "$here/cxa-atexit251.c" trial
"$out/trial" volume
"$out/trial"
