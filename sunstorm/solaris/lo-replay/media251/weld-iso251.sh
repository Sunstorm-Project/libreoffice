#!/bin/bash
# Private development media from an existing staged Solaris 2.5.1 image.
set -eu
cd "$(dirname "$0")"
base=${1:?pass the prepared office-iso.sh directory}
test -f "$base/exercise251.sh"
test -f "$base/libreoffice/program/libsofficeapp.so"
test -f "$base/libreoffice/program/libvclplug_genlo.so"
test "$(wc -l <weld-missing-signatures251.tsv)" -eq 1
grep -q 'u"scrollbars.ui"' owned-files251.inc
grep -q 'syncScroll251' owned-adapters251.inc
for lib in stock251.so native-gen.so; do
    LC_ALL=C grep -aq 'sst251_embedded_canvas_v1' "$lib"
    LC_ALL=C grep -aq 'sst251_strip_v1' "$lib"
    LC_ALL=C grep -aq 'sst251_embedded_scroll_v1' "$lib"
done
d=$(mktemp -d /private/tmp/lo-weld251.XXXXXX)
echo "$d"
cp -cR "$base"/. "$d/"
p="$d/libreoffice/program"
cp stock251.so "$p/libsofficeapp.so"
cp native-gen.so "$p/libvclplug_genlo.so"
cmp stock251.so "$p/libsofficeapp.so"
cmp native-gen.so "$p/libvclplug_genlo.so"
# The stock relink above replaces the already staged DT_NEEDED entry.
if test -f "$p/lo_curl.so.4"; then
    python3 curl-stage251.py "$p" "$p/lo_curl.so.4"
fi
if [[ ${PREVIEW251:-0} == 1 ]]; then
    test "$(shasum -a 256 "$p/libsdlo.so" | cut -d' ' -f1)" = 4b73a9ce73b60ffa03c7f2498637ed7fc06c47ea1cfc19aedb66ba4557b8e03c
    tar xf preview-demand251.tar -C "$p" libsdlo.so
    python3 preview-fixture251.py "$d/pages.odg"
fi
cd "$d"
COPYFILE_DISABLE=1 tar -cf "$d.iso" --format iso9660 *
shasum -a 256 libreoffice/program/libsdlo.so libreoffice/program/libsofficeapp.so libreoffice/program/libvclplug_genlo.so "$d.iso" > "$d.sha256"
echo "$d.iso"
