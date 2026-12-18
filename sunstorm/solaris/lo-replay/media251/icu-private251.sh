#!/bin/bash
# Private, fixed package trial only. Never replace the system ICU.
set -eu
m=/out/media251
source <(sed '/^cd /d; /^sparc-sun-solaris2.7-objcopy/,$d' "$m/icu251/build.sh")
inventory=$(realpath "$1")
trial=$(mktemp -d /tmp/icu251.XXXXXX)
echo "$trial"
cd "$trial"
python3 "$m/icu-exports251.py" "$inventory"
for variant in control publicC private; do
 mkdir -p "$variant"
 (
 cd "$variant"
 for part in uc i18n; do
   lib=libicu$part.so.78
   base="$m/icu251/$lib"
   args=()
   if test "$variant" = control; then
     if test "$part" = uc; then echo '{ local: _Z17__gthread_triggerv; };' >control.map; args+=("-Wl,--version-script=control.map"); fi
   else
     args+=("-Wl,--version-script=$part.map,--gc-sections")
   fi
   if test "$part" = i18n; then
     args+=("$src"/i18n/*.o ./libicuuc.so.78)
   else
     args+=("$src"/common/*.o)
   fi
   build "$part" "${args[@]}" "$m/icu251/libicudata.so.78" >"$part.log"

   sparc-sun-solaris2.7-strip --strip-unneeded "$lib"
   if test "$variant" != control; then
     sparc-sun-solaris2.7-nm -D --defined-only "$lib"|awk '{print $3}'|LC_ALL=C sort > "$part.defined"
     LC_ALL=C comm -23 "$part.required" "$part.defined" > "$part.missing"
     test ! -s "$part.missing" || { head "$part.missing"; exit 2; }
   fi
   sha256sum "$lib"; echo "$variant $lib $(stat -c%s "$lib")"
 done
 )
done
python3 "$m/icu-audit251.py"
