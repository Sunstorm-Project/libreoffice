set -eu
release=${1:-release251.tar}
d=$(mktemp -d /private/tmp/lo-office251.XXXXXX)
echo "$d"
tar xzf ../desktop.tar.gz -C "$d" libreoffice
p=$d/libreoffice/program
tar xf "$release" -C "$p"
if test "${MODULE_ADVICE251:-0}" = 1; then
    tar xf module-advice251.tar -C "$p" libswlo.so libsclo.so libsdlo.so
fi
if test "${SERVICE_ADVICE251:-0}" = 1; then
    tar xf trace-service251.tar -C "$p" libconfigmgrlo.so libpackage2.so libucpfile1.so libfilterconfiglo.so libi18npoollo.so libvclplug_genlo.so
fi
if test "${ADVICE251:-0}" = 1; then
    if test "${DEP_ADVICE251:-0}" = 1; then
        cp dep-advice251.bin "$p/soffice.bin"
    else
        cp advice251.bin "$p/soffice.bin"
    fi
fi
comm -23 <(cd "$p"; ls |grep -E '\.so(\.[0-9]+)*$'|sort) <(tar tf "$release" |sed 's,^./,,' |sort)
if test "${EXACT251:-0}" = 1; then
    cp exact251.so "$p/libcairo-lo.so.2"
fi
cp combined/prng* combined/start-prng.sh "$p"
cp ../stages/lean-profile.xcu ../stages/blank.odt office-run.sh watch251 fonts.conf "$d"
if test "${MOTIF_ONLY251:-0}" = 1; then
    cmp cde-cui.so "$p/libcuilo.so"
    python3 cde-page251.py "$d/libreoffice/share/config/soffice.cfg/cui/ui/appearance.ui"
    python3 motif-profile251.py "$d/lean-profile.xcu"
    sed -i '' '/^set -eu$/a\
export SST251_MOTIF=1
' "$d/office-run.sh"
fi
for i in main impress; do gzip -dc ../stages/$i.xcd.gz >"$d/libreoffice/share/registry/$i.xcd"; done
if test "${MOTIF_ONLY251:-0}" = 1; then
    python3 new-menu251.py "$d/libreoffice/share/registry"
fi
# Only substitute the exact pair verified by once-test.sh on the SS2.
control=4e2b725d7ad1ba0130cabef73f5828a3708fad97dbc52bcd88a390fa81ae7880
fixed=8da58d4867b1510945ab25ba1a97c6d242d71a4674c335e9f9104cd2a50d39f8
echo "$control  $p/libicuuc.so.78" | shasum -a 256 -c -
echo "$fixed  fixed251.so" | shasum -a 256 -c -
extras=()
if test "${ONCE251:-0}" = 1; then
    extras=(once-test.sh fixed251.so once251)
    cp "${extras[@]}" "$d"
    mkdir "$d/fixed"
    cp fixed251.so "$d/fixed/libicuuc.so.78"
    extras+=(fixed)
else
    cp fixed251.so "$p/libicuuc.so.78"
fi
cp blank.ods blank.odg "$d"
extras+=(blank.ods blank.odg)
if test "${MOTIF251:-0}" = 1; then
    cp menu251 "$d"
    extras+=(menu251)
fi
if test "${PIPE251:-0}" = 1; then
    cp -R pipewake pipecheck checkpipe.sh "$d"
    extras+=(pipewake pipecheck checkpipe.sh)
fi
cd "$d"
COPYFILE_DISABLE=1 tar -cf "$d.iso" --format iso9660 libreoffice office-run.sh watch251 fonts.conf lean-profile.xcu blank.odt ${extras[@]+"${extras[@]}"}
ls -lh "$d.iso"
