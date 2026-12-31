#!/bin/ksh
# SPDX-License-Identifier: MPL-2.0
# Run inside an interactive Solaris CDE session with the SS2 package mounted.
set -eu
umask 077
: "${HOME:?}" "${DISPLAY:?}"
test -r /mnt/office-run.sh && test -x /mnt/libreoffice/program/soffice.bin || {
    echo "Mount the SS2 office package at /mnt first" >&2
    exit 1
}
types=$HOME/.dt/types
folder=$HOME/.dt/Sunstorm/LibreOffice
mkdir -p "$types" "$folder"
for name in LoWriter LoCalc LoDraw; do
    test -r "/mnt/cde251/$name.m.pm"
    # CDE identifies an action by the basename of an executable empty file.
    if test ! -f "$folder/$name"; then
        (set -C; : > "$folder/$name")
        chmod 700 "$folder/$name"
    fi
    if test -s "$folder/$name" || test ! -x "$folder/$name"; then
        echo "Unexpected CDE action file $folder/$name" >&2
        exit 1
    fi
done
# dtwm reads .fp at session startup or Restart Workspace Manager.
# Check both files before installing either. Never restart a user's desktop.
for ext in dt fp; do
    src="/mnt/cde251/office.$ext"
    dst=$types/sunstorm-office.$ext
    test -r "$src"
    if test -f "$dst"; then
        cmp -s "$src" "$dst" || {
            echo "Conflicting CDE definitions in $dst" >&2
            exit 1
        }
    fi
done
for ext in dt fp; do
    dst=$types/sunstorm-office.$ext
    if test ! -f "$dst"; then
        (set -C; cat "/mnt/cde251/office.$ext" > "$dst")
    fi
done
/usr/dt/bin/dtaction ReloadActions
exec /usr/dt/bin/dtfile -folder "$folder"
