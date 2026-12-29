#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Link the verified text arrangement again with just the new string order.
set -euo pipefail
recipe=$(cd "$(dirname "$0")" && pwd)
work=${1:?ordered link}
u=${2:?SDK usr}
t=${3:?fresh output with pool.bin}
profile=$work/desktop/profile
frames=$recipe/readonly-frames251.ld
o=$profile/lib
dest=$work/linked
source "$recipe/desktop-link251.sh"
members=(class_type_info.o si_class_type_info.o vmi_class_type_info.o tinfo.o)
if [[ ${4:-} == proof ]]; then
    cd "$dest"
    pool_args=(-Wl,-u,sst_pool_anchor "$dest/pool.o")
    class_args=()
    desktop_binary "$dest" "$profile/visibility.map" "$profile/main.o" \
        -Wl,-T,"$dest/control/streams.ld",--emit-relocs -o "$t/control.proof"
    class_args=("${members[@]/#/$dest/inputs/}")
    desktop_binary "$dest" "$dest/trial.map" "$profile/main.o" \
        -Wl,-T,"$dest/trial/streams.ld",--emit-relocs -o "$t/proof"
    exit
fi
[[ $# == 3 ]]
(cd "$t"; sparc-sun-solaris2.7-as -32 -Av7 --fatal-warnings -o pool.o "$recipe/data-pool251.s")
pool_args=(-Wl,-u,sst_pool_anchor "$t/pool.o")
cd "$dest"
for mode in control trial; do
    out=$t/$mode
    mkdir "$out"
    class_args=()
    flags=$profile/visibility.map
    if [[ $mode == trial ]]; then
        flags=$dest/trial.map
        class_args=("${members[@]/#/$dest/inputs/}")
    fi
    desktop_binary "$dest" "$flags" "$profile/main.o" -Wl,-T,"$dest/$mode/streams.ld" \
        -Wl,-Map="$out/exec.map" -o "$out/exec"
    sparc-sun-solaris2.7-strip --strip-unneeded -o "$out/soffice.bin" "$out/exec"
done
