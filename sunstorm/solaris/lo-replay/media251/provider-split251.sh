#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Relink from a verified ordered build. Keep the reference untouched.
set -euo pipefail
recipe=$(cd "$(dirname "$0")" && pwd)
work=$(realpath "$1")
program=$(realpath "$2")
u=$(realpath "$3")
runtime=$(realpath "$4")
mkdir "$5"
dest=$(realpath "$5")
profile=$work/desktop/profile
o=$profile/lib
frames=$recipe/readonly-frames251.ld
source "$recipe/desktop-link251.sh"
cd "$dest"
python3 -IB "$recipe/provider-split251.py" "$profile" "$work/linked" "$program" "$dest"
desktop_adapter "$dest"
stripper=sparc-sun-solaris2.7-strip
"$stripper" --strip-unneeded libsofficeapp.so
# The providers import functions from the fixed executable. Check the full
# executable and transitive scope together before accepting the outputs.
for list in libsst*.so.objects; do
    module=${list%.objects}
    "$cc" -mcpu=v7 -nostdlib -shared -Wl,-z,text,--gc-sections,--eh-frame-hdr \
        -Wl,-soname,"$module",--version-script,"$module.map",-T,"$frames" \
        -Wl,--wrap=_Unwind_Resume,--wrap=sem_trywait "${mutex_flags[@]}" \
        -L"$u/lib" -Wl,-rpath-link,"$u/lib:$o" \
        "$(crt crti)" "$(crt crtbeginS)" "@$list" -Wl,--as-needed \
        "$o"/libuno_{cppuhelpergcc3,cppu,salhelpergcc3,sal}.so.3 \
        "$runtime/libstdc++.so.6" "$o/libsolcompat.so.1" \
        -lposix4 -lpthread -lthread -ldl -lnsl -lsocket -lm -lc -lw -lgcc \
        "$(crt crtendS)" "$(crt crtn)" -o "$module"
    "$stripper" --strip-unneeded "$module"
done
# Retain only the shared UNO interface identities and their bases.
# Several unrelated filter and migration modules also export these types.
sparc-sun-solaris2.7-ld -r --gc-sections -u _ZTIN3com3sun4star4task4XJobE \
    -u _ZTIN3com3sun4star8document24XExtendedFilterDetectionE \
    -u _ZTIN3com3sun4star2io17XActiveDataSourceE \
    "$profile/objects/sax/source/expatwrap/saxwriter.o" \
    "$profile/objects/CxxObject/framework/source/jobs/shelljob.o" \
    "$profile/objects/CxxObject/framework/source/dispatch/oxt_handler.o" -o interfaces.o
members=(class_type_info.o si_class_type_info.o vmi_class_type_info.o tinfo.o)
class_args=("$dest/interfaces.o" "${members[@]/#/$work/linked/inputs/}")
pool_args=(-Wl,-u,sst_pool_anchor "$work/pooled/pool.o")
desktop_binary "$dest" "$work/linked/trial.map" "$profile/main.o" \
    -Wl,-T,"$work/linked/trial/streams.ld",-Map,"$dest/exec.map" -o "$dest/exec"
"$stripper" --strip-unneeded -o soffice.bin exec
