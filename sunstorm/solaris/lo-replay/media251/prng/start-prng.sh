# Source once from ksh with a newly-created private $d and absolute $base.
umask 077
: "${d:?private directory required}" "${base:?binary directory required}"
export SOLCOMPAT_EGD_SOCKET="$d/prng.sock"
for g in /usr/bin/ps /usr/bin/vmstat /usr/bin/netstat /usr/bin/ls /usr/bin/iostat /usr/bin/uptime; do
    test -x "$g" || { echo "missing gatherer $g"; exit 1; }
done
(
    unset LD_LIBRARY_PATH
    exec "$base/prngd" -f -m 0600 -c "$base/prngd.conf" -s "$d/prng.seed" "$SOLCOMPAT_EGD_SOCKET"
) >"$d/prng.log" 2>&1 &
prng_pid=$!
stop_prng() {
    kill "$prng_pid" 2>/dev/null || :
    wait "$prng_pid" || :
}
trap 'stop_prng' EXIT
trap 'exit 1' HUP INT TERM
prng_attempt=0
until (unset LD_LIBRARY_PATH; "$base/prngcheck" "$SOLCOMPAT_EGD_SOCKET"); do
    prng_attempt=$((prng_attempt+1))
    if ! kill -0 "$prng_pid" 2>/dev/null || test "$prng_attempt" -ge 120; then
        echo 'PRNGD did not become ready'
        tail "$d/prng.log"
        exit 1
    fi
    sleep 3
done
