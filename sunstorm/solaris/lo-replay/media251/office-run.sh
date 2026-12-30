#!/bin/ksh
set -eu
case ${SST251_RECOVERY_MODE-norestore} in
    norestore) ;;
    normal) test "${OOO_DISABLE_RECOVERY+x}" != x || exit 2 ;;
    *) exit 2 ;;
esac
# Distinguish File > New from the reproducible file-import workload.
# Only the latter needs a named, writable ODF before the first edit.
case ${1-writer} in
    writer|calc|draw) target=private:factory/s${1-writer} ;;
    fixture-writer) fixture=blank.odt ;;
    fixture-calc) fixture=blank.ods ;;
    fixture-draw) fixture=blank.odg ;;
    reopen)
        test "$#" = 2 || exit 2
        target=$2
        test -f "$target" || { echo "Missing document: $target" >&2; exit 1; }
        case "$target" in /*) ;; *) target=$PWD/$target ;; esac
        ;;
    version) ;;
    *) exit 2 ;;
esac
if test "${1-writer}" != reopen; then test "$#" -le 1 || exit 2; fi
sample=0
if test "${SST251_PHASE_MARKS:-0}" = 1 || test "${SST251_SAMPLE_1S:-0}" = 1 ||
   test "${SST251_PROCESS_DETAIL:-0}" = 1 || test "${SST251_LINGU_TRACE:-0}" = 1; then
    sample=1
fi
umask 077
ulimit -c 0
d=/var/tmp/lo251.$$
mkdir "$d"
state=$d
case ${SST251_PROFILE_MODE:-fresh} in
  fresh) ;;
  initialize|reuse)
    state=${SST251_SESSION_HOME:?missing private suite home}
    case "$state" in /var/tmp/lo251suite.[0-9]*) ;; *) exit 2;; esac
    case ${state#/var/tmp/lo251suite.} in *[!0-9]*) exit 2;; esac
    test -d "$state" && test ! -L "$state" || exit 2
    ;;
  *) exit 2;;
esac
if test "${SST251_PROFILE_MODE:-fresh}" = reuse; then
    test -s "$state/profile/user/registrymodifications.xcu"
else
    mkdir "$state/profile" "$state/profile/user"
    cp /mnt/lean-profile.xcu "$state/profile/user/registrymodifications.xcu"
fi
base=/mnt/libreoffice/program
export LD_LIBRARY_PATH="$base:/usr/openwin/lib:/usr/dt/lib" LC_ALL=C
export SST251_MOTIF=1
export SST251_PREVIEW_DISK=1 SST251_PAINT_BANDS=1 SST251_LINGU_DEMAND=1
if test "${UFS251:-0}" = 1; then
    # Stage before starting the process sampler. Use a fresh private path.
    ufs=/export/home/lo251.$$
    free=$(df -k /export/home | awk 'END {print $(NF-2)}')
    case "$free" in ''|*[!0-9]*) exit 2;; esac
    test "$free" -ge 98304 || { echo "Insufficient staging space"; exit 2; }
    mkdir "$ufs"
    for lib in libsofficeapp.so libsstpngwrite.so; do
        cp "$base/$lib" "$ufs/"
        cmp "$base/$lib" "$ufs/$lib"
    done
    export LD_LIBRARY_PATH="$ufs:$LD_LIBRARY_PATH"
    echo "Verify mapping with pldd before attributing reads to $ufs"
fi
if test -f /mnt/fixed/libicuuc.so.78; then
    export LD_LIBRARY_PATH=/mnt/fixed:$LD_LIBRARY_PATH
fi
if test "${PIPE251:-0}" = 1; then
    test -f /mnt/pipewake/libuno_sal.so.3
    export LD_LIBRARY_PATH=/mnt/pipewake:$LD_LIBRARY_PATH
fi
export XAUTHORITY=${XAUTHORITY:-$HOME/.Xauthority}
export HOME=$state TMPDIR=$d SAL_USE_VCLPLUGIN=gen FONTCONFIG_FILE=/mnt/fonts.conf FONTCONFIG_PATH=/mnt
cd "$d"
if test "$sample" = 1; then
    echo "$d"
    uname -a
    swap -s || echo swap-report-status=$?
fi
# The system service belongs to the administrator. Never create, stop or
# replace it here. Use the same readiness probe as the private service.
egd_mode=${SST251_EGD_MODE-private}
case "$egd_mode" in
    private) . "$base/start-prng.sh" ;;
    system)
        export SOLCOMPAT_EGD_SOCKET=/var/run/egd-pool
        (unset LD_LIBRARY_PATH; "$base/prngcheck" "$SOLCOMPAT_EGD_SOCKET") || {
            echo "System EGD check failed at $SOLCOMPAT_EGD_SOCKET" >&2
            exit 1
        }
        ;;
    *) echo "Invalid SST251_EGD_MODE" >&2; exit 2 ;;
esac
if test "${1:-}" = version; then
    "$base/soffice.bin" "-env:UserInstallation=file://$state/profile" --version
    exit 0
fi
case ${1-writer} in
    fixture-*)
        target=$d/$fixture
        cp "/mnt/$fixture" "$target"
        chmod 600 "$target"
        ;;
esac
export SST251_CONCURRENCY=4 SAL_NO_XINITTHREADS=1
if test "$sample" = 1; then echo "$target"; fi
# Keep the historical six-launch command reproducible. A normal run
# omits the disable switch and uses the profile's recovery settings.
case ${SST251_RECOVERY_MODE-norestore} in
    norestore) set -- --norestore --nologo ;;
    normal) set -- --nologo ;;
    *) exit 2 ;;
esac
# Sample the launch environment after staging, before starting LibreOffice.
# Keep this short-lived process out of uninstrumented runs.
if test "${SST251_PHASE_MARKS:-0}" = 1; then
    /mnt/watch251 --available >/dev/cua/a
fi
if test "${SST251_LINGU_TRACE:-0}" = 1; then touch process.start; fi
# Separate the two single-write producers from arbitrary stdio output.
# Create the activity file before either process starts.
if test "${SST251_UNO:-0}" = 1; then
    test "${SST251_PHASE_MARKS:-0}" = 1 || exit 2
    : >activity251
    "$base/soffice.bin" "-env:UserInstallation=file://$state/profile" "$@" "$target" 3>>activity251 >>log 2>&1 &
else
    "$base/soffice.bin" "-env:UserInstallation=file://$state/profile" "$@" "$target" >>log 2>&1 &
fi
pid=$!
if test "$sample" = 1; then
    echo pid=$pid
    if test "$egd_mode" = private && test "${SST251_PROCESS_DETAIL-0}" = 1; then
        /mnt/watch251 "$pid" "$prng_pid" >process.log 2>watch.err &
    else
        /mnt/watch251 "$pid" >process.log 2>watch.err &
    fi
    sampler=$!
    if test "${SST251_LINGU_TRACE:-0}" = 1; then
        /bin/ksh /mnt/lingu-watch251.sh "$pid" "$target" &
    fi
    # The exercise parent already records system paging for the entire run.
    if test "${SST251_PARENT_VMSTAT:-0}" != 1; then
        sleep 5
        tail -5 log
        vmstat 5 6 | tee "$d/startup.vmstat"
        tail -5 log
        tail -4 process.log
    fi
fi
wait "$pid" || {
    status=$?
    echo status=$status
    echo "office $status" >failure251
    tail log
    exit 1
}
if test "${SST251_PHASE_MARKS:-0}" = 1; then
    # Solaris ksh can lose a completed second job while waiting for the
    # office PID. Require the sampler's own final status in this run's directory.
    remaining=30
    while test ! -f watch.done && test "$remaining" -gt 0; do
        sleep 1
        remaining=$((remaining-1))
    done
    if test ! -f watch.done || ! read watcher status extra <watch.done ||
       test "$watcher" != "$sampler" || test "$status" != 0 || test -n "$extra"; then
        echo "sampler expected $sampler" >failure251
        if test -f watch.done; then cat watch.done >>failure251; fi
        cat watch.err >&2
        exit 1
    fi
    echo "launch251 $1 ${SST251_PROFILE_MODE:-fresh} ${target##*.} $pid $egd_mode" >/dev/cua/a
fi
if test "$sample" = 1 && test "${SST251_PROFILE_MODE:-fresh}" != fresh; then
    test -s "$state/profile/user/registrymodifications.xcu"
    echo "profile251 $SST251_PROFILE_MODE $state" >/dev/cua/a
    for cache in "$state"/.cache/fontconfig/*; do
        test -f "$cache" || continue
        echo "fontcache251 $(ls -in "$cache")" >/dev/cua/a
    done
fi
