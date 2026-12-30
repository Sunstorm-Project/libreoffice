#!/bin/bash
# One fresh private UFS overlay, CDE terminal focused, no other office process.
set -eu
vm=$1
app=$2
dest=$3
media=${MEDIA251:-../media251}
case "$app" in
    writer) ext=odt; menu='Styles.*Table|LibreOfficeDev Writer';;
    calc) ext=ods; menu='Sheet.*Data|LibreOfficeDev Calc';;
    draw) ext=odg; menu='Page.*Shape|LibreOfficeDev Draw';;
    *) exit 2;;
esac
# Reject a missing indexed package receipt before launching Calc. The
# saved and reopened cells still have to pass their independent RGB checks.
if [[ $app == calc && -n ${SST251_NAV_REFERENCE:-} ]]; then
    python3 check-cells251.py --check-reference "$SST251_NAV_REFERENCE" "$vm"
fi
# This diagnostic has extra phase markers and tracing. Never mix it with
# the normal six-launch cost comparison or an execution profile.
corrections=
case ${SST251_CORRECTION_PROBE-0} in
    0) ;;
    1)
        [[ $app = writer && ${SST251_PHASE_MARKS-0} = 1 &&
           ${SST251_REUSE_PROFILE-0} = 0 && ${SST251_EXECUTED-0} = 0 &&
           ${SST251_ADDIN_PROBE-0} = 0 && ${SST251_FRAME_CLOCK-0} = 0 &&
           -z ${SST251_NAV_REFERENCE-} ]] || exit 2
        corrections=1 ;;
    *) exit 2 ;;
esac
recovery=${SST251_RECOVERY_MODE-norestore}
case "$recovery" in
    norestore) ;;
    normal) [[ ${SST251_PHASE_MARKS:-0} == 1 ]] || exit 2 ;;
    *) exit 2 ;;
esac
egd_mode=${SST251_EGD_MODE-private}
case $egd_mode in
    private) ;;
    system) [[ ${SST251_PHASE_MARKS:-0} == 1 ]] || exit 2 ;;
    *) exit 2 ;;
esac
case ${SST251_PROCESS_DETAIL-0} in
    0) ;;
    1) [[ ${SST251_PHASE_MARKS:-0} == 1 ]] || exit 2 ;;
    *) exit 2 ;;
esac
case ${SST251_DEP_RANDOM-0} in
    0) ;;
    1) [[ ${SST251_PHASE_MARKS:-0} == 1 ]] || exit 2 ;;
    *) exit 2 ;;
esac
case ${SST251_EXEC_RANDOM-0}:${SST251_MODULE_RANDOM-0} in
    0:0) ;;
    1:0|0:1|1:1) [[ ${SST251_PHASE_MARKS:-0} == 1 ]] || exit 2 ;;
    *) exit 2 ;;
esac
ram=${SST251_CURVE_RAM:-16}
case ${SST251_UNO-0} in
    0) ;;
    1) [[ $ram == 64 && ${SST251_PHASE_MARKS-0} == 1 &&
          ${SST251_ADDIN_PROBE-0} == 0 && ${SST251_EXECUTED-0} == 0 &&
          ${SST251_PROVIDER_MAPS-0} != pages && -z $corrections ]] || exit 2 ;;
    *) exit 2 ;;
esac
new_only=0
if [[ $# != 3 ]]; then
    # Separate startup diagnostic. Keep the six-launch workload intact.
    [[ $# == 4 && $4 == --new && $ram == 64 &&
       ${SST251_PHASE_MARKS:-0} == 1 && ${SST251_REUSE_PROFILE:-0} == 0 &&
       ${SST251_EXECUTED:-0} == 0 && ${SST251_ADDIN_PROBE:-0} == 0 &&
       ${SST251_PROVIDER_MAPS:-0} != pages && -z $corrections &&
       -z ${SST251_NAV_REFERENCE:-} && ${SST251_EXEC_RANDOM:-0} == 0 &&
       ${SST251_DEP_RANDOM:-0} == 0 && ${SST251_MODULE_RANDOM:-0} == 0 ]] || exit 2
    new_only=1
fi
case "$ram" in
    16) role=qualification ;;
    32|48) role=memory-development ;;
    64) role=ui-development ;;
    *) exit 2 ;;
esac
addin_mode=()
case ${SST251_ADDIN_PROBE:-0} in
    0) ;;
    1)
        [[ $app == calc && ${SST251_PHASE_MARKS:-0} == 1 && -s ${SST251_ADDIN_UFS:-} &&
           -z ${SST251_NAV_REFERENCE:-} && ${SST251_EXECUTED:-0} == 0 ]] || exit 2
        if [[ $ram == 16 && ${SST251_FRAME_CLOCK:-0} == 1 ]]; then
            addin_mode=(--pressure)
        elif [[ $ram != 64 ]]; then
            exit 2
        fi ;;
    *) exit 2 ;;
esac
maps=
case ${SST251_PROVIDER_MAPS-0} in
    0) ;;
    1|pages)
        [[ $ram == 64 && ${SST251_PHASE_MARKS-0} == 1 &&
           ${SST251_EXECUTED-0} == 0 && ${SST251_ADDIN_PROBE-0} == 0 ]] || exit 2
        maps=$SST251_PROVIDER_MAPS
        source provider-libraries251.sh
        if [[ $maps == pages && -n $corrections ]]; then exit 2; fi ;;
    *) exit 2 ;;
esac
grep -qx "ram_MiB=$ram" "$vm/test-mode.txt"
grep -qx "role=$role" "$vm/test-mode.txt"
grep -qx disk_bytes_per_second=4194304 "$vm/test-mode.txt"
# phase52 is the host plugin's one-byte marker. Check the pairing
# before typing a command or creating any per-editor results.
if [[ -e "$vm/text-profile251.json" && ( $ram != 64 || ! -f "$vm/visits327" || ! -f "$vm/blocks52" ) ]]; then
    echo 'Incomplete 64 MiB execution profile' >&2
    exit 2
fi
if [[ -e "$vm/text-profile251.json" || -e "$vm/phase52" || ${SST251_EXECUTED:-0} == 1 ]]; then
    if [[ ${SST251_EXECUTED:-0} != 1 || ! -f "$vm/phase52" || ! -w "$vm/phase52" ]] ||
       [[ $(wc -c <"$vm/phase52") -ne 1 ]]; then
        echo "SS2 phase tracing requires SST251_EXECUTED=1 and a writable one-byte phase52" >&2
        exit 2
    fi
fi
mkdir "$dest"
out=$dest/$app
unset SST251_FRAME_PATH
case ${SST251_FRAME_CLOCK-0} in
    0|1) ;;
    *) exit 2 ;;
esac
observe_input(){
    local phase=$1 action=$2 input=$3
    if [[ ${SST251_FRAME_CLOCK-0} == 1 ]]; then
        local delay=2
        if [[ $phase == open || $phase == reopen || $phase == new ]]; then delay=37; fi
        if [[ $action == type_text ]]; then
            SST251_FRAME_PATH="$out-$phase.clock" python3 keys.py "$vm" "$input" "$delay"
        else
            SST251_FRAME_PATH="$out-$phase.clock" python3 mouse.py "$vm" "sendkey $input" wait2
        fi
    else
        "$action" "$input"
    fi
}
type_text(){ python3 keys.py "$vm" "$1" 2; }
key(){ python3 mouse.py "$vm" "sendkey $1" wait2; }
io(){
    if [[ ${SST251_FRAME_CLOCK-0} == 1 && -f "$out-$1.clock" ]]; then
        python3 symbol-io251.py "$vm" "$app-$1" "$2" "$out-$1.clock"
    else
        python3 symbol-io251.py "$vm" "$app-$1" "$2"
    fi
    if [[ ${SST251_EXECUTED:-0} == 1 ]]; then
        python3 mark-executed251.py "$vm" "$app-$1"
    fi
}
snap(){
    io "$1" 1200
    if [[ ${SST251_PHASE_MARKS:-0} == 1 ]]; then
        printf '%s %s\n' "$app-$1" "$(( $(wc -c <"$vm/serial.log") - start ))" >>"$out-$mode.offsets"
    fi
    python3 mouse.py "$vm" wait1
    sleep 1
    magick "$vm/screen.ppm" "$out-$1.png"
    magick "$out-$1.png" -crop 1110x125+5+0 -resize 160% png:- |
        tesseract stdin stdout --psm 6 2>/dev/null >"$out-$1.ocr"
}
run_app(){
    mode=$1
    profile=fresh
    if [[ ${SST251_REUSE_PROFILE:-0} == 1 ]]; then
        profile=reuse
        if [[ $app == calc && $mode == open ]]; then
            profile=initialize
            type_text $'unset SST251_SESSION_HOME; mkdir /var/tmp/lo251suite.$$ && SST251_SESSION_HOME=/var/tmp/lo251suite.$$ && export SST251_SESSION_HOME\n'
        fi
    fi
    start=$(wc -c <"$vm/serial.log")
    marker="SST251_RECOVERY_MODE=$recovery "
    if [[ ${SST251_UNO-0} == 1 ]]; then marker+="SST251_UNO=1 "; fi
    if [[ -n $corrections ]]; then marker+="SST251_UI_TRACE=1 "; fi
    if [[ $egd_mode == system ]]; then
        marker+="SST251_EGD_MODE=system "
    fi
    if [[ ${SST251_PROCESS_DETAIL-0} == 1 ]]; then
        marker+="SST251_PROCESS_DETAIL=1 "
    fi
    if [[ ${SST251_EXEC_RANDOM-0} == 1 ]]; then
        marker+="SST251_EXEC_RANDOM=1 "
    fi
    if [[ ${SST251_DEP_RANDOM-0} == 1 ]]; then
        marker+="SST251_DEP_RANDOM=1 "
    fi
    if [[ ${SST251_MODULE_RANDOM-0} == 1 ]]; then
        marker+="SST251_MODULE_RANDOM=1 "
    fi
    if [[ ${SST251_PHASE_MARKS:-0} == 1 ]]; then
        marker+="SST251_PHASE_MARKS=1 "
        : >"$out-$mode.offsets"
    fi
    arg=
    if [[ $mode = new ]]; then arg=new
    elif [[ $mode = reopen || $app = draw ]]; then arg=reopen; fi
    io "$mode-start" 0
    # The launcher already exports paint bands, language demand and disk
    # previews. Duplicating them overflows the SS2 terminal input line.
    local command="${marker}SST251_PROFILE_MODE=$profile /bin/ksh /mnt/exercise251.sh $app $arg"
    if [[ -n $maps ]]; then
        command="/bin/ksh maps251/watch >maps251/$app-$mode 2>maps251/$app-$mode.err & $command"
    fi
    if (( ${#command} >= 255 )); then
        echo "SS2 terminal command too long" >&2
        exit 2
    fi
    observe_input "$mode" type_text "$command"$'\n'
    if [[ ${SST251_FRAME_CLOCK-0} == 0 ]]; then sleep 35; fi
    snap "$mode"
    grep -Eiq "$menu" "$out-$mode.ocr" || { echo "Check $mode window"; exit 3; }
}
finish(){
    sample=$1
    key ctrl-q
    for i in {1..300}; do
        tail -c "+$((start+1))" "$vm/serial.log" >"$out-$mode.log"
        if grep -aq "^failed251 $app-$sample " "$out-$mode.log"; then
            grep -a -A2 "^failure251 $app-$sample " "$out-$mode.log" >&2
            exit 4
        fi
        if grep -aq " $app-$sample.txt" "$out-$mode.log" &&
           python3 "$media/metrics251.py" "$out-$mode.log" "$app-$sample.txt" "$out-$mode.txt" 2>"$out-$mode.err"; then
            if [[ ${SST251_PHASE_MARKS:-0} == 1 ]]; then
                python3 process-use251.py --check "$out-$mode" "${SST251_PROCESS_DETAIL-0}"
                local route=$ext
                if [[ $mode == new ]]; then route=private:factory/s$app; fi
                python3 launch-policy251.py "$out-$mode.log" "$recovery" "$profile" "$route" "${SST251_EXEC_RANDOM-0}" "${SST251_MODULE_RANDOM-0}" "${SST251_DEP_RANDOM-0}" "$egd_mode"
            fi
            if [[ $profile != fresh ]]; then
                home=$(awk -v mode="$profile" '$1=="profile251" && $2==mode {print $3}' "$out-$mode.log" | tr -d '\r')
                [[ $home =~ ^/var/tmp/lo251suite\.[0-9]+$ ]] || exit 5
                if [[ $profile == initialize ]]; then
                    printf '%s\n' "$home" >"$vm/profile251.home"
                else
                    [[ $home == "$(cat "$vm/profile251.home")" ]] || exit 5
                fi
            fi
            io "$mode-exit" 0
            cp "$vm/symbol-io.tsv" "$out-io.tsv"
            if [[ ${SST251_ADDIN_PROBE:-0} == 1 && $app == calc ]]; then
                if [[ $mode == reopen ]]; then
                    python3 "$media/../ss2-16/check-addins251.py" "$vm" "$SST251_ADDIN_UFS" ${addin_mode[@]+"${addin_mode[@]}"}
                fi
            elif [[ ${SST251_PHASE_MARKS:-0} == 1 ]]; then
                python3 "$media/../ss2-16/phase-cost251.py" "$vm" --apps "$app" --modes "$mode" --marked --folder "$dest" --curve-ram "$ram" ${corrections:+--corrections}
            fi
            if [[ ${SST251_UNO-0} == 1 ]]; then
                python3 service-activity251.py "$out-$mode" >"$out-$mode.uno.tsv"
            fi
            if [[ -n $maps ]]; then collect_maps; fi
            return
        fi
        sleep 3
    done
    echo "Missing completed $mode metrics" >&2
    exit 4
}
if [[ $new_only == 1 || ${SST251_CHECK_DEPTH:-0} == 1 ]]; then
    # Check the actual qualification display before starting disk counters.
    offset=$(wc -c <"$vm/serial.log")
    if [[ -n ${SST251_CURVE_RAM:-} ]]; then
        type_text $'/usr/sbin/prtconf | grep Memory >/dev/cua/a\n'
    fi
    type_text $'/usr/openwin/bin/xdpyinfo | grep depth >/dev/cua/a\n'
    for attempt in {1..30}; do
        tail -c "+$((offset+1))" "$vm/serial.log" >"$out-depth.txt"
        if grep -q 'depth of root window: *8 planes' "$out-depth.txt"; then break; fi
        sleep 1
    done
    grep 'depth of root window: *8 planes' "$out-depth.txt"
    if [[ -n ${SST251_CURVE_RAM:-} ]]; then
        grep -Ei "^Memory size: +$ram +Megabytes" "$out-depth.txt"
    fi
fi
if [[ -n $maps && ( $app == calc || $new_only == 1 ) ]]; then prepare_maps; fi
type_text $'cd /var/tmp; umask 077; mount -F lofs -o ro /export/home/lo37 /mnt\n'
if [[ $new_only == 1 ]]; then
    run_app new
    finish new
    exit 0
fi
if [[ $app = draw ]]; then
    type_text $'cp /mnt/pages.odg draw.odg; chmod 600 draw.odg\n'
fi
run_app open
case $app in
    writer)
        observe_input edit type_text 'Sunstorm SS2'
        snap edit
        observe_input break key ctrl-ret
        snap break
        observe_input second type_text 'Second page'
        snap second
        if [[ -n $corrections ]]; then
            # Use the same word, delimiter and following letter both times.
            # Keep the first page unchanged for the normal ODT transfer check.
            for step in first repeat; do
                type_text ' teh x'
                snap "correction-$step"
            done
        fi
        key ctrl-home;;
    calc)
        observe_input first type_text $'21\n'
        snap first
        observe_input formula type_text $'=A1*2\n'
        snap formula
        if [[ ${SST251_ADDIN_PROBE:-0} == 1 ]]; then
            # Separate diagnostic session. Start the provider with an
            # argument hint, then use the function twice and verify the file.
            exercise_addin(){
                local provider=$1 name=$2 first=$3 again=$4
                type_text "=$name"
                observe_input "$provider-hint" key shift-9
                snap "$provider-hint"
                type_text "$first"
                key shift-0
                observe_input "$provider-first" key ret
                snap "$provider-first"
                type_text "=$name"
                key shift-9
                type_text "$again"
                key shift-0
                observe_input "$provider-repeat" key ret
                snap "$provider-repeat"
            }
            exercise_addin analysis DEC2HEX 255 254
            exercise_addin date ROT13 A3 A4
            exercise_addin pricing OPT_PROB_HIT '1;1;0;1;1;0' '1;1;0;1;0;0'
        fi
        key ctrl-home;;
    draw)
        key tab
        observe_input select key f2
        snap select
        key ctrl-a
        type_text 'Sunstorm SS2'
        key esc
        observe_input home key esc;;
esac
navigate(){
    if [[ -n ${SST251_NAV_REFERENCE:-} ]]; then
        python3 "$media/../ss2-16/visual-nav251.py" "$out-$1.visual" --capture \
            "$vm" "$app" "$1" "$SST251_NAV_REFERENCE"
    else
        key "$2"
    fi
}
snap home
navigate down pgdn
snap down
if [[ $app = draw ]]; then navigate back pgup; else navigate back ctrl-home; fi
snap back
observe_input save key ctrl-s
snap save
if [[ $app = draw ]]; then
    finish again
    type_text $'uuencode draw.odg saved.odg >/dev/cua/a\n'
    sleep 5
else
    finish test
fi
python3 "$media/verify-saved.py" "$vm/serial.log" "$out.$ext"
if [[ -n $corrections ]]; then
    python3 check-corrections251.py "$out.odt" "$out-open.log"
fi
run_app reopen
if [[ $app = calc ]]; then
    python3 check-cells251.py "$out-save.png" "$out-reopen.png"
fi
if [[ $app = writer ]]; then key ctrl-end; snap end; fi
finish again
