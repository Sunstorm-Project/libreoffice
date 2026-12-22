#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Keep the installed C and C++ entry points and the original ICU data.
set -euo pipefail
recipes=$(cd "$(dirname "$0")" && pwd)
dest=$PWD
provider=$(cd "$1" && pwd)/libstdc++.so.6
original=$(cd "$2" && pwd)
source <(sed '/^cd /d; /^sparc-sun-solaris2.7-objcopy/,$d' "$recipes/icu251/build.sh")
for part in uc i18n;do
    file=$original/libicu$part.so.78
    {
        printf '{\n global:\n'
        sparc-sun-solaris2.7-nm -D --defined-only "$file" | awk '{print $3}' | LC_ALL=C sort |
            awk '!/^[A-Za-z_0-9]+$/ {exit 1} {print "  "$1";"}'
        printf ' local: *;\n};\n'
    } >"$dest/$part.map"
done
for mode in control unwind shared;do
    (
        cd "$dest/$mode"
        if [[ $mode != control ]];then
            deps[0]=$provider
            link+=(-Wl,--wrap=_Unwind_Resume)
        fi
        if [[ $mode == shared ]];then
            link+=(-Wl,-T,"$recipes/readonly-frames251.ld")
        fi
        for part in uc i18n;do
            lib=libicu$part.so.78
            objects=("$src"/common/*.o)
            if [[ $part == i18n ]];then objects=("$src"/i18n/*.o ./libicuuc.so.78);fi
            build "$part" "-Wl,--version-script=$dest/$part.map,--gc-sections" \
                "${objects[@]}" "$m/icu251/libicudata.so.78" >"$part.log"
            sparc-sun-solaris2.7-strip --strip-unneeded "$lib"
            sha256sum "$lib"
        done
    )
done
