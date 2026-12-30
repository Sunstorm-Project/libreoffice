# SPDX-License-Identifier: MPL-2.0
# For a fresh 64 MiB diagnostic overlay only. Keep the installed tree read-only.
# Run from the same CDE terminal as the workbook. No process-id guesses in
# the host. The observer samples the one office process in this guest.
observer=provider-libraries251
require_binary=/usr/proc/bin/pldd
if [[ $maps == pages ]]; then
    observer=page-window251
    require_binary=/export/home/lo37/page-window251
fi
prepare_maps(){
    local script offset
    if [[ ${SST251_UNO-0} == 1 && -f "$vm/maps251.received" ]]; then
        # The previous launch in this private guest already transferred
        # the observer. Check both the saved receipt and the live bytes.
        cmp "$observer.ksh" "$vm/maps251.received"
    else
        offset=$(wc -c <"$vm/serial.log")
        script=$(cat "$observer.ksh")
        type_text $'cd /var/tmp && umask 077 && mkdir maps251 && test -x '"$require_binary"$' && echo mapready251 >/dev/cua/a\n'
        tail -c "+$((offset+1))" "$vm/serial.log" | grep -aq '^mapready251'
        type_text $'cat >maps251/watch\n'
        type_text "$script"$'\n'
        key ctrl-d
    fi
    offset=$(wc -c <"$vm/serial.log")
    type_text $'cat maps251/watch >/dev/cua/a\n'
    tail -c "+$((offset+1))" "$vm/serial.log" | tr -d '\r' >"$vm/maps251.received"
    cmp "$observer.ksh" "$vm/maps251.received"
}
collect_maps(){
    local name="$app-$mode" offset
    offset=$(wc -c <"$vm/serial.log")
    # Let the private observer record process exit before copying its file.
    type_text "wait; cat maps251/$name maps251/$name.err >/dev/cua/a && echo done251 $name >/dev/cua/a"$'\n'
    for i in {1..30}; do
        tail -c "+$((offset+1))" "$vm/serial.log" >"$out-$mode.maps"
        if grep -aq "^done251 $name" "$out-$mode.maps"; then
            python3 -IB "$observer.py" --check "$out-$mode" "$app"
            return
        fi
        sleep 1
    done
    echo "Incomplete provider trace for $name" >&2
    exit 4
}
