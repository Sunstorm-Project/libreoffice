set -eu
d=$(mktemp -d /private/tmp/lo-mount.XXXXXX)
tar xzf ../desktop.tar.gz -C "$d" libreoffice
cp -R extra probe check.sh "$d"
cp ../stages/lean-profile.xcu ../stages/blank.odt "$d"
gzip -dc ../stages/stream.gz >"$d/libreoffice/program/libcomphelper.so"
gzip -dc ../../lo-full/canonical-tag.gz >"$d/libreoffice/program/libi18nlangtag.so"
for i in main impress; do gzip -dc ../stages/$i.xcd.gz >"$d/libreoffice/share/registry/$i.xcd"; done
cd "$d"
COPYFILE_DISABLE=1 tar -cf "$d.iso" --format iso9660 libreoffice extra probe check.sh lean-profile.xcu blank.odt
tar tf "$d.iso" |grep -E 'soffice.bin|check.sh|libsolcompat.so.1'
test ! -e /private/tmp/lo251-v2.iso
mv "$d.iso" /private/tmp/lo251-v2.iso
ls -lh /private/tmp/lo251-v2.iso
