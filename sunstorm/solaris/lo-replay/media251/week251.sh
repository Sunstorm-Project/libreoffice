#!/bin/bash
set -eu
m=/out/media251
# Reuse the Solaris 2.5.1 ICU link inputs in their original order.
source <(sed '/^cd /d; /^sparc-sun-solaris2.7-objcopy/,$d' "$m/icu251/build.sh")
out=/tmp/week251
mkdir -p "$out"
cd "$src/i18n"
python3 - "$out" <<'PY'
from pathlib import Path
import sys
s=Path('calendar.cpp').read_text()
old='''    Locale min(desiredLocale);
    min.minimizeSubtags(myStatus);
    Locale useLocale;
    if ( uprv_strlen(desiredLocale.getCountry()) == 0 ||
         (uprv_strlen(desiredLocale.getScript()) > 0 && uprv_strlen(min.getScript()) == 0) ) {'''
assert s.count(old)==1
s=s.replace(old,'''    // Only the explicit script + country case consults the minimized script.
    bool needMax = uprv_strlen(desiredLocale.getCountry()) == 0;
    if (!needMax && uprv_strlen(desiredLocale.getScript()) > 0) {
        Locale min(desiredLocale);
        min.minimizeSubtags(myStatus);
        needMax = uprv_strlen(min.getScript()) == 0;
    }
    Locale useLocale;
    if (needMax) {''')
(Path(sys.argv[1])/'calendar.cpp').write_text(s)
PY
sparc-sun-solaris2.7-g++ -mcpu=v7 -mtune=cypress -Os -D__EXTENSIONS__ -include /out/icu-compat.h -DHAVE_GCC_ATOMICS=0 -D_REENTRANT -DU_HAVE_ELF_H=1 -DU_HAVE_POPEN=0 -I. -I../common -DU_ALL_IMPLEMENTATION -DU_ATTRIBUTE_DEPRECATED= -DU_I18N_IMPLEMENTATION -std=c++20 -O2 -fno-strict-aliasing -Wall -c -DPIC -fPIC -o "$out/calendar.o" "$out/calendar.cpp"
objects=("$src"/i18n/*.o)
cd "$out"
build i18n "${objects[@]}" "$m/icu251/libicuuc.so.78" "$m/icu251/libicudata.so.78"
cmp libicui18n.so.78 "$m/icu251/libicui18n.so.78"
found=0
for i in "${!objects[@]}"; do
    if [[ ${objects[i]} == "$src/i18n/calendar.o" ]]; then objects[i]="$out/calendar.o"; found=1; fi
done
test "$found" = 1
build i18n "${objects[@]}" "$m/icu251/libicuuc.so.78" "$m/icu251/libicudata.so.78"
symbols(){ sparc-sun-solaris2.7-nm -D "$1"|awk '{print $(NF-1),$NF}'|LC_ALL=C sort; }
diff <(symbols "$m/icu251/libicui18n.so.78") <(symbols libicui18n.so.78)
deps251(){ readelf -d "$1"|grep -E 'NEEDED|SONAME|TEXTREL|RPATH|RUNPATH'; }
diff <(deps251 "$m/icu251/libicui18n.so.78") <(deps251 libicui18n.so.78)
sparc-sun-solaris2.7-strip --strip-unneeded -o "$m/week251.so" libicui18n.so.78
