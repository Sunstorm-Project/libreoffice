# SPDX-License-Identifier: MPL-2.0
# For a fresh 64 MiB diagnostic overlay only. Keep the installed tree read-only.
# Run from the same CDE terminal as the workbook. No process-id guesses in
# the host. The observer samples the one office process in this guest.
prepare_maps(){
    local script offset
    script=$(cat provider-libraries251.ksh)
    type_text $'cd /var/tmp && umask 077 && mkdir maps251 && test -x /usr/proc/bin/pldd && echo mapready251 >/dev/cua/a\n'
    grep -aq '^mapready251' "$vm/serial.log"
    type_text $'cat >maps251/watch\n'
    type_text "$script"$'\n'
    key ctrl-d
    offset=$(wc -c <"$vm/serial.log")
    type_text $'cat maps251/watch >/dev/cua/a\n'
    tail -c "+$((offset+1))" "$vm/serial.log" | tr -d '\r' >"$vm/maps251.received"
    cmp provider-libraries251.ksh "$vm/maps251.received"
}
collect_maps(){
    local name="$app-$mode" offset
    offset=$(wc -c <"$vm/serial.log")
    # Let the private observer record process exit before copying its file.
    type_text "wait; cat maps251/$name maps251/$name.err >/dev/cua/a && echo done251 $name >/dev/cua/a"$'\n'
    for i in {1..30}; do
        tail -c "+$((offset+1))" "$vm/serial.log" >"$out-$mode.maps"
        if grep -aq "^done251 $name" "$out-$mode.maps"; then
            python3 -IB provider-libraries251.py --check "$out-$mode" "$app"
            return
        fi
        sleep 1
    done
    echo "Incomplete provider trace for $name" >&2
    exit 4
}
