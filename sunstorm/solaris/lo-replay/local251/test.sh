#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# The parent holds the exclusive runner lock through cleanup.
set -euo pipefail
root=$1
cache=$2
mode=$3
here=$(cd "$(dirname "$0")" && pwd)
u=$(cd "$here/../ss2-16" && pwd)
cd "$u"
lab="$root/work/ss2-lab"
cwd="$root/assessment/lo-replay/ss2-16"
icons="$root/work/lo-assembly/kit162/icons"
[[ "$cache" == "$root/work/lo-runs/local251" && ( "$mode" == test || "$mode" == media ) ]]
if [[ "$mode" == test ]]; then
    [[ -f "$lab/private/ss2-root" && ! -L "$lab/private/ss2-root" &&
       -r "$lab/private/ss2-root" && -s "$lab/private/ss2-root" ]] || {
        echo "Missing private SS2 lab login input" >&2
        exit 1
    }
fi
n=$(mktemp -d "$cache/session.XXXXXX")
guest=
vm=
base=
stop_guest() {
    if [[ -n "$guest" ]]; then
        if kill -0 "$guest" 2>/dev/null; then
            if [[ -S "$vm/monitor" && -f "$vm/owner251" ]]; then
                python3 -IB "$here/quit.py" "$vm" "$n" || kill -TERM "$guest"
            else
                kill -TERM "$guest"
            fi
        fi
        local status=0
        wait "$guest" || status=$?
        guest=
        return "$status"
    fi
}
cleanup() {
    local result=$?
    trap - EXIT INT TERM
    stop_guest || result=1
    if [[ -z "$guest" ]]; then
        for item in "$vm" "$base"; do
            if [[ "$item" == /private/tmp/lo-ss2.?????? && -f "$item/owner251" ]] &&
               [[ "$(cat "$item/owner251")" == "$n" ]]; then
                rm -rf -- "$item"
            fi
        done
    fi
    if [[ -f "$n/package/SHA256SUMS" ]]; then cp "$n/package/SHA256SUMS" "$n/package.sha256"; fi
    rm -rf -- "$n/package" "$n/suite.iso"
    echo "$result" >"$n/status"
    if [[ "$mode" == test ]]; then
        rm -rf -- "$cache/previous-test"
        if [[ -d "$cache/latest-test" ]]; then mv "$cache/latest-test" "$cache/previous-test"; fi
        mv "$n" "$cache/latest-test"
    else
        rm -rf -- "$n"
    fi
    exit "$result"
}
trap cleanup EXIT
trap 'exit 130' INT TERM
cp -cR "$cache/package" "$n/package"
fixture="$root/work/lo-assembly/tdf120731.odt"
hash=07f5a7a712a44860db7b783c282c8e5cd519b75237530025aad46176235abd1e
echo "$hash  $fixture" | shasum -a 256 -c -
cp "$fixture" "$n/package/tree/"
cp session251.sh "$n/package/tree/"
(cd "$n/package/tree" && shasum -a 256 session251.sh >>"$n/package/SHA256SUMS")
echo "$hash  tdf120731.odt" >>"$n/package/SHA256SUMS"
LC_ALL=C sort -k2 -o "$n/package/SHA256SUMS" "$n/package/SHA256SUMS"
python3 -IB control_inventory251.py "$n/package/tree/libreoffice" "$icons/toolbar251.json" >"$n/controls.jsonl"
python3 -IB package-ufs251.py "$n/package" --iso "$n/suite.iso"
if [[ "$mode" == media ]]; then exit 0; fi
# A run can span several hours. Keep each driver's Python imports and the
# final coverage join on the same revision while source work continues.
drivers="$n/drivers"
mkdir "$drivers"
for file in exercise-*251.py check-cells251.py control-results251.py menu-observations251.py live-toolbar251.py visual-nav251.py; do
    [[ -f "$file" && ! -L "$file" ]]
    cp "$file" "$drivers/"
done
(cd "$drivers"; shasum -a256 *.py >SHA256SUMS)
verify_drivers() {
    (cd "$drivers"; shasum -a256 -c SHA256SUMS >/dev/null)
}

[[ -r "$lab/desklogin.py" && -x "$lab/qemu-system-sparc-ss2" ]]
unset SS2_TEST_RAM SS2_UFS_BASE SS2_ISO SS2_DISK_CAP BASE
wait_screen() {
    local limit=$((SECONDS+$2))
    while (( SECONDS < limit )); do
        kill -0 "$guest"
        python3 mouse.py "$vm"
        tesseract "$vm/screen.ppm" stdout 2>/dev/null >"$vm/ocr"
        if grep -Eiq "$1" "$vm/ocr"; then return 0; fi
        sleep 1
    done
    echo "Timed out waiting for $1" >&2
    return 1
}
boot() {
    local name=$1
    shift
    (cd "$cwd"; exec env SS2_TEST_RAM=64 "$@" bash "$u/boot.sh") >"$n/$name.path" 2>"$n/$name.log" &
    guest=$!
    for i in {1..90}; do
        kill -0 "$guest"
        if [[ -s "$n/$name.path" ]]; then
            vm=$(head -1 "$n/$name.path")
            [[ "$vm" =~ ^/private/tmp/lo-ss2\.[a-zA-Z0-9]{6}$ && "$vm" != "$base" && ! -L "$vm" ]]
            if [[ -S "$vm/monitor" ]]; then break; fi
        fi
        sleep 1
    done
    [[ -S "$vm/monitor" ]]
    ps -p "$guest" -o command= | grep -F "$vm/root.qcow2" >/dev/null
    (set -C; echo "$n" >"$vm/owner251")
    wait_screen 'Type b \(boot\)' 90
    python3 keys.py "$vm" $'b disk -r\n' 0
    wait_screen 'user name' 240
    python3 keys.py "$vm" $'root\n' 0
    wait_screen 'password' 90
    (cd "$lab"; python3 -IB - "$vm" <<'PY'
from pathlib import Path
import sys
s = Path('desklogin.py').read_text()
if s.count("'desk.sock'") != 1:
    raise ValueError('check private login helper')
exec(s.replace("'desk.sock'", repr(sys.argv[1]+'/monitor')))
PY
    )
    wait_screen 'File Manager|Help Viewer|Introducing the Desktop' 240
    if ! grep -Eiq 'File Manager' "$vm/ocr"; then
        python3 mouse.py "$vm" 'sendkey alt-tab'
        wait_screen 'File Manager' 60
    fi
    python3 mouse.py "$vm" 'sendkey ctrl-t'
    wait_screen 'Terminal|dtterm|Console' 140
}
boot base "SS2_ISO=$n/suite.iso"
python3 -IB install-ufs251.py "$vm" --panel
wait_screen 'Program terminated' 100
stop_guest
base=$vm
vm=
qemu-img check -q "$base/root.qcow2"
python3 -IB package-ufs251.py "$n/package" --installed "$base/root.qcow2"
SST251_UFS_PREFIX=/export/home/lo37/ python3 -IB ufs-map251.py "$base/root.qcow2" "$n/package/tree" --qcow2 >"$n/map.tsv"
shasum -a256 "$n/package/SHA256SUMS" "$n/map.tsv" "$base/root.qcow2" >"$n/provenance305.txt"
first_failure=0
for app in writer calc draw; do
    app_rc=0
    name=$app
    part=1
    while true; do
        shasum -a256 -c "$n/provenance305.txt"
        verify_drivers
        boot "$name" SS2_DISK_CAP=4 "SS2_UFS_BASE=$base/root.qcow2"
        # A terminal title can appear before the shell accepts input.
        # Require a fresh response at each stage and never replay a mount.
        python3 -IB install-ufs251.py "$vm" --editor >"$n/$name-setup.log" 2>&1 || {
            cat "$n/$name-setup.log" >&2
            exit 1
        }
        if SST251_PRIVATE_MEDIA="$vm" SST251_SESSION_INPUT="$vm" python3 -IBu "$drivers/exercise-session251.py" "$vm" "$app" "$n/$app" "$icons" "$n/controls.jsonl" "$n/provenance305.txt" --fixture "$fixture" >"$n/$name-session.log" 2>&1; then
            rc=0
        else
            rc=$?
            echo "$name session failed ($rc)" >&2
            if (( app_rc == 0 )); then app_rc=$rc; fi
            if (( first_failure == 0 )); then first_failure=$rc; fi
        fi
        stop_guest
        [[ "$(cat "$vm/owner251")" == "$n" ]]
        rm -rf -- "$vm"
        vm=
        if (( rc != 75 )); then break; fi
        # Only an unsuccessful child with remaining cases returns 75.
        # Never reuse the failed guest or run the failed case again.
        ((part+=1))
        name=$app-$part
    done
    echo "$app_rc" >"$n/$app.status"
done
# Include evidence recorded before a failed case.
shopt -s nullglob
verify_drivers
if python3 -IB "$drivers/control-results251.py" "$n/controls.jsonl" "$n/package/SHA256SUMS" \
        "$n"/{writer,calc,draw}/*/observations.jsonl --exclusions "$n/exclusions.jsonl" \
        >"$n/coverage.partial" 2>"$n/coverage.log"; then
    mv "$n/coverage.partial" "$n/coverage.jsonl"
else
    rc=$?
    echo "Control evidence validation failed ($rc)" >&2
    if (( first_failure == 0 )); then first_failure=$rc; fi
fi
exit "$first_failure"
