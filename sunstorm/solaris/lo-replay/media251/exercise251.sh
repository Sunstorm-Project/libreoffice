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
    /bin/ksh /mnt/office-run.sh "$@" &
    process=$!
    status=0
    wait "$process" || status=$?
    kill "$watcher" || :
    uuencode "$sample.vmstat" "$sample.vmstat" >/dev/cua/a
    if test "${SST251_UI_TRACE:-0}" = 1; then
        egrep '^(pending251|ui251|tree251) ' "lo251.$process/log" >/dev/cua/a || :
    fi
    test "$status" = 0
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
elif test "${2:-}" = reopen; then
    sample="$1-again"
    run reopen "/var/tmp/$1.$ext"
    uuencode "lo251.$process/process.log" "$1-again.txt" >/dev/cua/a
else
    sample="$1-test"
    run "$1"
    cp "lo251.$process/blank.$ext" "$1.$ext"
    chmod 600 "$1.$ext"
    uuencode "$1.$ext" "saved.$ext" >/dev/cua/a
    uuencode "lo251.$process/process.log" "$1-test.txt" >/dev/cua/a
fi
