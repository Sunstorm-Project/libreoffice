#!/bin/ksh
set -eu
umask 077
cd /var/tmp
export SST251_XSCROLL=1 PIPE251=1 SST251_SAMPLE_1S=1
case "$1" in
 writer) ext=odt ;;
 calc) ext=ods ;;
 draw) ext=odg ;;
 *) exit 2 ;;
esac
run() {
    vmstat 5 > "$sample.vmstat" &
    watcher=$!
    SST251_PARENT_VMSTAT=1 /bin/ksh /mnt/office-run.sh "$@" &
    process=$!
    status=0
    wait "$process" || status=$?
    # A dead system sampler must not count as a measured success.
    if ! kill "$watcher" || ! test -s "$sample.vmstat"; then
        echo "failure251 $sample vmstat $watcher" >/dev/cua/a
        if test "$status" = 0; then status=1; fi
    fi
    wait "$watcher" 2>/dev/null || :
    if test -s "$sample.vmstat"; then
        uuencode "$sample.vmstat" "$sample.vmstat" >/dev/cua/a
    fi
    if test "${SST251_PHASE_MARKS:-0}" = 1 && test -f "lo251.$process/log"; then
        grep '^parents251 ' "lo251.$process/log" >/dev/cua/a || :
    fi
    if test "${SST251_UNO:-0}" = 1 && test "$status" = 0; then
        test -s "lo251.$process/activity251"
        cat "lo251.$process/activity251" >/dev/cua/a
    fi
    if test "${SST251_UI_TRACE:-0}" = 1; then
        egrep '^(pending251|ui251|tree251) ' "lo251.$process/log" >/dev/cua/a || :
    fi
    if test "$status" != 0; then
        # Keep diagnostic captures distinct from successful checkpoints.
        dir=lo251.$process
        echo "failure251 $sample launcher $status $dir" >/dev/cua/a
        if test -s "$dir/failure251"; then
            cat "$dir/failure251" >/dev/cua/a
        fi
        if test -s "$dir/watch.err"; then
            cat "$dir/watch.err" >/dev/cua/a
        fi
        if test -s "$dir/process.log"; then
            uuencode "$dir/process.log" "$sample.failed.txt" >/dev/cua/a
        fi
        # Keep stderr separate from trusted phase markers. A failed
        # capture must still leave the original failure terminator.
        if test -s "$dir/log"; then
            if tail -8192c "$dir/log" >"$dir/log.tail" && test -s "$dir/log.tail"; then
                uuencode "$dir/log.tail" "$sample.failed.log" >/dev/cua/a || :
            fi
        fi
        echo "failed251 $sample $status" >/dev/cua/a
        exit "$status"
    fi
    test -s "lo251.$process/process.log"
}
if test "$1" = draw && test "${2:-}" = fixture; then
    case "$3" in
        cairo) unset SST251_XSCROLL ;;
        xcopy) export SST251_XSCROLL=1 ;;
        *) exit 2 ;;
    esac
    sample="draw-$3"
    cp /mnt/draw.odg "$sample.odg"
    chmod 600 "$sample.odg"
    run reopen "/var/tmp/$sample.odg"
    grep '^DRAW251 ' "lo251.$process/log" >/dev/cua/a || :
    uuencode "lo251.$process/process.log" "$sample.txt" >/dev/cua/a
elif test "${2:-}" = new; then
    # This is a distinct, untitled launch. There is no save destination.
    test "$#" = 2 || exit 2
    sample="$1-new"
    run "$1"
    uuencode "lo251.$process/process.log" "$sample.txt" >/dev/cua/a
elif test "${2:-}" = reopen; then
    sample="$1-again"
    run reopen "/var/tmp/$1.$ext"
    uuencode "lo251.$process/process.log" "$1-again.txt" >/dev/cua/a
elif test "$#" = 1; then
    sample="$1-test"
    run "fixture-$1"
    cp "lo251.$process/blank.$ext" "$1.$ext"
    chmod 600 "$1.$ext"
    uuencode "$1.$ext" "saved.$ext" >/dev/cua/a
    uuencode "lo251.$process/process.log" "$1-test.txt" >/dev/cua/a
else
    exit 2
fi
