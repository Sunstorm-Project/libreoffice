#!/bin/ksh
# SPDX-License-Identifier: MPL-2.0
# Run inside an interactive Solaris CDE session with the SS2 package mounted.
set -eu
umask 077
: "${HOME:?}"
# CDE gathers personal application groups at the next login. The separate
# Front Panel subpanel is opt-in and needs the installed UFS paths.
case "$#:${1-}" in
    0:) mode=open; set -- dt ;;
    1:--install) mode=install; set -- dt ;;
    1:--install-panel)
        for icon in LoSuite LoWriter LoCalc LoDraw; do
            cmp -s "/mnt/cde251/$icon.m.pm" "/export/home/lo37/cde251/$icon.m.pm" || {
                echo "Missing or mismatched installed icon $icon" >&2
                exit 1
            }
        done
        mode=install; set -- dt fp ;;
    *) echo "Usage: open.sh [--install|--install-panel]" >&2; exit 2 ;;
esac
if test "$mode" = open; then : "${DISPLAY:?}"; fi
test -r /mnt/office-run.sh && test -x /mnt/libreoffice/program/soffice.bin || {
    echo "Mount the SS2 office package at /mnt first" >&2
    exit 1
}
types=$HOME/.dt/types
folder=$HOME/.dt/appmanager/LibreOffice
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
for ext in "$@"; do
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
for ext in "$@"; do
    dst=$types/sunstorm-office.$ext
    if test ! -f "$dst"; then
        (set -C; cat "/mnt/cde251/office.$ext" > "$dst")
    fi
done
test "$mode" = install && exit 0
/usr/dt/bin/dtaction ReloadActions
exec /usr/dt/bin/dtfile -folder "$folder"
