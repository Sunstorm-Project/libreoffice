#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Reproduce the independent control with the archived entry and bindings.
# class-runtime251.sh then regenerates those inputs and verifies the link.
set -euo pipefail
recipe=$(cd "$(dirname "$0")" && pwd)
previous=${1:?508 build}
profile=${2:?new profile}
u=${3:?SDK usr}
services=${4:?services.rdb}
dest=${5:?fresh link directory}
for item in "$previous" "$profile" "$u" "$services" "$dest"; do [[ $item == /* ]]; done
for file in body order.ld visibility.map main.o control.sha256; do
    cmp "$previous/desktop/profile/$file" "$profile/$file"
done
# An archived receipt is never rewritten in place.
[[ ! "$profile/control.sha256" -ef "$previous/desktop/profile/control.sha256" ]]
[[ $# == 5 || $# == 6 ]]
mkdir "$dest"
if [[ $# == 6 ]]; then
    # The placement pass supplies a private copy of the original profile.
    # Check the receipt and selector inventory before passing it to ld.
    [[ $6 == /* && ! "$profile/order.ld" -ef "$previous/desktop/profile/order.ld" ]]
    python3 -IB "$recipe/desktop-runs251.py" check-selection "$profile/order.ld" "$6"
    cp "$6" "$profile/order.ld"
fi
dir=$dest/independent
mkdir -p "$dir/control"
o=$profile/lib
frames=$recipe/readonly-frames251.ld
source "$recipe/desktop-link251.sh"
desktop_entry "$dir"
cp "$previous/linked/"{bind.o,libsofficeapp.so} "$dir/"
(cd "$profile"; sparc-sun-solaris2.7-as -32 -Av7 --fatal-warnings -o "$dir/pool.o" "$recipe/data-pool251.s")
if [[ $# == 6 ]]; then
    # Ordering starts from the already upgraded link. Only the selector changes.
    cmp "$previous/desktop/profile/pool.bin" "$profile/pool.bin"
    cmp "$previous/linked/pool.o" "$dir/pool.o"
else
python3 -IB "$recipe/command-pool251.py" "$previous/desktop/profile/pool.bin" "$profile/pool.bin" "$previous/desktop/profile/pool.bin"
python3 -IB "$recipe/command-pool251.py" "$previous/linked/pool.o" "$dir/pool.o" "$previous/desktop/profile/pool.bin"
fi
python3 -IB "$recipe/desktop-inputs251.py" prepare "$profile" "$u" "$dir"
pool_args=(-Wl,-u,sst_pool_anchor "$dir/pool.o")
class_args=()
desktop_binary "$dir" "$profile/visibility.map" "$profile/main.o" -o "$dir/control/exec"
sparc-sun-solaris2.7-strip --strip-unneeded -o "$dir/control/soffice.bin" "$dir/control/exec"
cp "$dir/libsofficeapp.so" "$dir/control/"
cmp "$dir/control/libsofficeapp.so" "$previous/linked/control/libsofficeapp.so"
(cd "$dir"; sha256sum control/{soffice.bin,libsofficeapp.so}) >"$profile/control.sha256"
cd "$dest"
bash "$recipe/class-runtime251.sh" "$profile" "$u" "$services"
for mode in control trial; do
    cmp "$mode/libsofficeapp.so" "$previous/linked/$mode/libsofficeapp.so"
done
