set -eu
release=${1:-release251.tar}
OPTIONAL251=${OPTIONAL251:-${LAZY_UI251:-0}}
if test "${LEAN_CONFIG251:-0}" = 1; then
    test "${COMPACT251:-0}" = 1 && test "$OPTIONAL251" = 1 || exit 2
fi
d=$(mktemp -d /private/tmp/lo-office251.XXXXXX)
echo "$d"
tar xzf ../desktop.tar.gz -C "$d" libreoffice
p=$d/libreoffice/program
tar xf "$release" -C "$p"
if test "${MODULE_ADVICE251:-0}" = 1; then
    tar xf module-advice251.tar -C "$p" libswlo.so libsclo.so libsdlo.so
fi
if test "${SERVICE_ADVICE251:-0}" = 1; then
    tar xf service-advice251.tar -C "$p" libconfigmgrlo.so libpackage2.so libucpfile1.so libfilterconfiglo.so libi18npoollo.so libvclplug_genlo.so
fi
if test "${CONFIG_POOL251:-0}" = 1; then
    tar xf config-pool251.tar -C "$p" libconfigmgrlo.so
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
if test "${OPTIONAL251:-0}" = 1; then
    test "${LAZY_UI251:-0}" = 1
    python3 split-optional251.py "$d/libreoffice/share/registry"
elif test "${LEGACY_REGISTRY_TEST251:-0}" = 1; then
    for i in main impress; do gzip -dc ../stages/$i.xcd.gz >"$d/libreoffice/share/registry/$i.xcd"; done
fi
if test "${MOTIF_ONLY251:-0}" = 1; then
    python3 new-menu251.py "$d/libreoffice/share/registry"
    python3 icon-index251.py "$d/libreoffice/share/config/images_colibre.zip" verify
    python3 sidebar-default251.py "$d/libreoffice/share/registry/main.xcd"
fi
if test "${LAZY_UI251:-0}" = 1; then
    tar xf lazy-ui251.tar -C "$p" libconfigmgrlo.so
    if test "${OPTIONAL251:-0}" = 1; then
        if test "${COMPACT251:-0}" = 1; then
            test "${OPTIONAL_PROBE251:-0}" = 0
            if test "${LEAN_CONFIG251:-0}" = 1; then
                tar xf lean-config251.tar -C "$p" libconfigmgrlo.so
            else
                tar xf compact251.tar -C "$p" libconfigmgrlo.so
            fi
        elif test "${OPTIONAL_PROBE251:-0}" = 1; then
            tar xf optional-probe251.tar -C "$p" libconfigmgrlo.so
        else
            tar xf optional251.tar -C "$p" libconfigmgrlo.so
        fi
    fi
    python3 split-ui251.py "$d/libreoffice/share/registry"
    if [[ ${KEYS251:-0} == 1 ]]; then
        test "${LEAN_CONFIG251:-0}" = 1
        tar xf keys-demand251.tar -C "$p" libconfigmgrlo.so
        python3 split-keys251.py "$d/libreoffice/share/registry"
    fi
fi
if test "${TRIM_INFO251:-0}" = 1; then
    python3 trim-info251.py "$d/libreoffice/share/registry"
fi
# Only substitute the exact pair verified by once-test.sh on the SS2.
control=4e2b725d7ad1ba0130cabef73f5828a3708fad97dbc52bcd88a390fa81ae7880
fixed=8da58d4867b1510945ab25ba1a97c6d242d71a4674c335e9f9104cd2a50d39f8
echo "$control  $p/libicuuc.so.78" | shasum -a 256 -c -
echo "$fixed  fixed251.so" | shasum -a 256 -c -
if test "${BANDS251:-0}" = 1; then
    cp bands251.so "$p/libcairo-lo.so.2"
fi
if test "${TEXT_READ251:-0}" = 1; then
    cp text-read251.so "$p/libsofficeapp.so"
fi
if test "${CORE8251:-0}" = 1; then
    cp core8-251.so "$p/libcairo-lo.so.2"
fi
if test "${NATIVE_WARNING251:-0}" = 1; then
    test "${COPY8251:-0}" = 1
    test "${WARNING_PROBE251:-0}" = 0
    tar xf warning-gen251.tar -C "$p" libvclplug_genlo.so
elif test "${COPY8251:-0}" = 1; then
    tar xf copy8-251.tar -C "$p" libvclplug_genlo.so
fi
if test "${INFO251:-0}" = 1; then
    test "${NATIVE_WARNING251:-0}" = 1
    test "${MOTIF_ONLY251:-0}" = 1
    tar xf info251.tar -C "$p" libswlo.so
    tar xf info-plugin251.tar -C "$p" libvclplug_genlo.so
fi
if test "${PAGES251:-0}" = 1; then
    tar xf pages251.tar -C "$p" libsdlo.so
fi
if test "${LOCALITY251:-0}" = 1; then
    cp locality251.so "$p/libsofficeapp.so"
fi
if test "${COMMAND_CACHE251:-0}" = 1; then
    test "${LAZY_UI251:-0}" = 1
    python3 command-table251.py "$d/libreoffice/share/registry" > "$d/commands.check"
    cmp command-table251.inc "$d/commands.check"
    cp command-cache251.so "$p/libsofficeapp.so"
    sed -i '' 's/^set -eu$/set -eu; export SST251_COMMANDS=1/' "$d/office-run.sh"
fi
if test "${DEFER_MENU251:-0}" = 1; then
    test "${COMMAND_CACHE251:-0}" = 1
    cp defer-menu251.so "$p/libsofficeapp.so"
    sed -i '' 's/^set -eu/set -eu; export SST251_DEFER_MENU=1/' "$d/office-run.sh"
fi
if test "${SECTIONS251:-0}" = 1; then
    test "${COMMAND_CACHE251:-0}" = 1
    cmp command-cache251.so "$p/libsofficeapp.so"
    python3 sections-abi251.py "$p" sections251.so
    cp sections251.so "$p/libsofficeapp.so"
fi
if test "${DIRECT251:-0}" = 1; then
    test "${COMMAND_CACHE251:-0}" = 1
    cmp command-cache251.so "$p/libsofficeapp.so"
    python3 command-table251.py "$d/libreoffice/share/registry" --direct > "$d/direct.check"
    cmp direct-table251.inc "$d/direct.check"
    cp direct251.so "$p/libsofficeapp.so"
fi
if test "${LINGU_DEMAND251:-0}" = 1; then
    cmp command-cache251.so "$p/libsofficeapp.so"
    cp lingu-demand251.so "$p/libsofficeapp.so"
fi
if test "${DIALOG251:-0}" = 1; then
    test "${INFO251:-0}" = 1
    cmp lingu-demand251.so "$p/libsofficeapp.so"
    cp dialog251.so "$p/libsofficeapp.so"
    tar xf dialog-plugin251.tar -C "$p" libvclplug_genlo.so
    python3 dialog-text251.py "$d/libreoffice/share/config/soffice.cfg"
    test "${MOTIF_ONLY251:-0}" = 1
    cmp dialog-plugin251.so "$p/libvclplug_genlo.so"
    grep -aq sst251_begin_form_v2 "$p/libvclplug_genlo.so"
    grep -aq SST251_ASYNC_FORM "$p/libsofficeapp.so"
    sed -i '' '/^export SST251_MOTIF=1$/a\
export SST251_DEFER_MESSAGE=1 SST251_ASYNC_FORM=1
' "$d/office-run.sh"
    grep -q '^export SST251_DEFER_MESSAGE=1 SST251_ASYNC_FORM=1$' "$d/office-run.sh"
fi
extras=()
if test "${SCROLL251:-0}" = 1; then
    cp scroll251.sh ../ss2-ui64/strip-writer.odt ../ss2-ui64/strip-calc.ods "$d"
    extras+=(scroll251.sh strip-writer.odt strip-calc.ods)
fi
if test "${DROP_RELA251:-0}" = 1; then
    cp drop-rela251.bin "$p/soffice.bin"
    sed -i '' 's/^set -eu/set -eu; export SST251_DROP_RELA=1/' "$d/office-run.sh"
    sed -i '' '/^cd "lo251.*pid"/a\
grep "^drop251" log > /dev/cua/a || :
' "$d/scroll251.sh"
fi
if test "${CENSUS251:-0}" = 1; then
    cp census251.so "$d"
    extras+=(census251.so)
    sed -i '' '/^"[$]base[/]soffice[.]bin".*>log 2>/s|^|LD_PRELOAD=/mnt/census251.so |' "$d/office-run.sh"
fi
if test "${MINCORE251:-0}" = 1; then
    cp mincore251.so "$d"
    extras+=(mincore251.so)
    sed -i '' '/^"[$]base[/]soffice[.]bin".*>log 2>/s|^|LD_PRELOAD=/mnt/mincore251.so |' "$d/office-run.sh"
fi
if test "${EXERCISE251:-0}" = 1; then
    cp exercise251.sh "$d"
    if test "${OPTIONAL_TRACE251:-0}" = 1; then
        sed -i '' 's/^set -eu$/set -eu; export SST251_UI_TRACE=1/' "$d/exercise251.sh"
    fi
    extras+=(exercise251.sh)
    if test "${LINGU_DEMAND251:-0}" = 1; then
        cp lingu-watch251.sh "$d"
        extras+=(lingu-watch251.sh)
    fi
    if test "${DRAW_FIXTURE251:-0}" = 1; then
        cp ../ss2-ui32/strip-draw.odg "$d/draw.odg"
        extras+=(draw.odg)
    fi
fi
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
if test "${LARGE251:-0}" = 1; then
    cp large251.so "$d"
    extras+=(large251.so)
    sed -i '' '/^"[$]base[/]soffice[.]bin".*>log 2>/s|^|LD_PRELOAD=/mnt/large251.so |' "$d/office-run.sh"
fi
if test "${MOTIF251:-0}" = 1; then
    cp menu251 "$d"
    extras+=(menu251)
fi
if test "${PIPE251:-0}" = 1; then
    cp -R pipewake pipecheck checkpipe.sh "$d"
    if test -n "${SST251_STRING_SAL:-}"; then
        cmp "$d/pipewake/libuno_sal.so.3" "$SST251_STRING_SAL/control.so"
        cp "$SST251_STRING_SAL/candidate.so" "$d/pipewake/libuno_sal.so.3"
    fi
    extras+=(pipewake pipecheck checkpipe.sh)
elif test -n "${SST251_STRING_SAL:-}"; then
    echo "String storage trial requires PIPE251=1" >&2
    exit 2
fi
if test "${CURL_DEMAND251:-0}" = 1; then
    python3 curl-stage251.py "$p"
    if test "${CURL_CHECK251:-0}" = 1; then
        cp curl-direct251 curl-check251 curl-run251.sh lo_curl.so.4 "$d"
        extras+=(curl-direct251 curl-check251 curl-run251.sh lo_curl.so.4)
    fi
fi
if test "${SPELL_FIXTURE251:-0}" = 1; then
    test "${EXERCISE251:-0}" = 1
    python3 spell-fixture251.py "$d"
    extras+=(test251.aff test251.dic)
fi
cd "$d"
COPYFILE_DISABLE=1 tar -cf "$d.iso" --format iso9660 libreoffice office-run.sh watch251 fonts.conf lean-profile.xcu blank.odt ${extras[@]+"${extras[@]}"}
ls -lh "$d.iso"
