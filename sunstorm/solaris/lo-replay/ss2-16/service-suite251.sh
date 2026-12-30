#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Run from ss2-16 after login in a fresh capped 64 MiB diagnostic VM.
# One foreground editor at a time. Reuse the same checked observer.
set -eu
vm=${1:?guest directory}
reference=${2:?indexed reference}
export SST251_PHASE_MARKS=1 SST251_CURVE_RAM=64 SST251_CHECK_DEPTH=1
export SST251_PROVIDER_MAPS=1 SST251_UNO=1 SST251_PROCESS_DETAIL=1
export SST251_RECOVERY_MODE=norestore SST251_FRAME_CLOCK=1
unset SST251_NAV_REFERENCE
for app in calc writer draw; do
    test ! -e "$vm/new-$app"
    test ! -e "$vm/warm-$app"
done
test ! -e "$vm/results"
test ! -e "$vm/maps251.received"
python3 -IB check-cells251.py --check-reference "$reference" "$vm"
for app in calc writer draw; do
    bash paired-ufs251.sh "$vm" "$app" "$vm/new-$app" --new >"$vm/$app-new.driver" 2>&1 ||
        { tail -12 "$vm/$app-new.driver" >&2; exit 1; }
    echo "$app untitled closed"
    dest=warm-$app
    if [[ $app == calc ]]; then dest=results; fi
    SST251_NAV_REFERENCE="$reference" bash paired-ufs251.sh "$vm" "$app" "$vm/$dest" >"$vm/$app.driver" 2>&1 ||
        { tail -12 "$vm/$app.driver" >&2; exit 1; }
    echo "$app edit, save and reopen closed"
done
